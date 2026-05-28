terraform {
  required_version = ">= 1.3.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project   = "aws-data-observability"
      ManagedBy = "Terraform"
      Owner     = "Lilian-cloudtech"
    }
  }
}

# ─── RDS SUBNET GROUP ──────────────────────────────────────────────────────

resource "aws_db_subnet_group" "main" {
  name       = "main-db-subnet-group"
  subnet_ids = var.private_subnet_ids

  tags = { Name = "main-db-subnet-group" }
}

# ─── RDS PARAMETER GROUP ───────────────────────────────────────────────────

resource "aws_db_parameter_group" "postgres" {
  name   = "postgres16-custom"
  family = "postgres16"

  parameter {
    name  = "log_connections"
    value = "1"
  }

  parameter {
    name  = "log_disconnections"
    value = "1"
  }

  parameter {
    name  = "log_duration"
    value = "1"
  }

  parameter {
    name  = "log_min_duration_statement"
    value = "1000" # Log queries taking > 1 second
  }
}

# ─── RDS INSTANCE ──────────────────────────────────────────────────────────

resource "aws_db_instance" "main" {
  identifier     = "main-postgres"
  engine         = "postgres"
  engine_version = "16.2"
  instance_class = "db.t3.micro" # Free Tier eligible

  db_name  = "appdb"
  username = "dbadmin"
  password = var.db_password # Use AWS Secrets Manager in production

  # Storage
  allocated_storage     = 20
  max_allocated_storage = 100
  storage_type          = "gp3"
  storage_encrypted     = true

  # Network
  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [var.rds_security_group_id]
  publicly_accessible    = false # Never expose RDS publicly

  # Availability
  multi_az               = false # Set true for production
  availability_zone      = "${var.aws_region}a"

  # Backup
  backup_retention_period = 7
  backup_window           = "03:00-04:00"
  maintenance_window      = "mon:04:00-mon:05:00"
  deletion_protection     = false # Set true for production

  # Monitoring
  monitoring_interval          = 60
  monitoring_role_arn          = aws_iam_role.rds_enhanced_monitoring.arn
  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]
  parameter_group_name         = aws_db_parameter_group.postgres.name

  # Deletion
  skip_final_snapshot = true # Set false for production

  tags = { Name = "main-postgres" }
}

# ─── ENHANCED MONITORING ROLE ──────────────────────────────────────────────

resource "aws_iam_role" "rds_enhanced_monitoring" {
  name = "rds-enhanced-monitoring-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "monitoring.rds.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "rds_monitoring" {
  role       = aws_iam_role.rds_enhanced_monitoring.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonRDSEnhancedMonitoringRole"
}

output "rds_endpoint" {
  value       = aws_db_instance.main.endpoint
  description = "RDS connection endpoint"
}
