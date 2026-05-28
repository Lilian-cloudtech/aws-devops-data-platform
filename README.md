# ⚙️ AWS DevOps & Data Platform

![AWS](https://img.shields.io/badge/AWS-DevOps-blue?logo=amazonaws)
![GitHub Actions](https://img.shields.io/badge/CI/CD-GitHub_Actions-black?logo=githubactions)
![Docker](https://img.shields.io/badge/Container-Docker-blue?logo=docker)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-blue?logo=postgresql)
![Terraform](https://img.shields.io/badge/IaC-Terraform-purple?logo=terraform)
![Status](https://img.shields.io/badge/Status-Production--Ready-brightgreen)

A fully automated DevOps and data engineering platform on AWS. Combines a GitHub Actions CI/CD pipeline with Docker containerisation, ECR, Terraform automation, RDS PostgreSQL, a Python ETL pipeline and AWS Cost Explorer FinOps reporting — all working together as a single deployable platform.

> Built on top of [aws-cloud-infrastructure-security](https://github.com/Lilian-cloudtech/aws-cloud-infrastructure-security) — this platform deploys into the secure VPC and is protected by the security monitoring stack.

---

## 🔄 How It All Connects

```
Developer pushes code
        │
        ▼
┌───────────────────────────────────────────────┐
│              GitHub Actions CI/CD             │
│                                               │
│  ┌──────────┐  ┌──────────┐  ┌─────────────┐ │
│  │  Lint &  │─►│  Test    │─►│ Docker Build│ │
│  │  Validate│  │ (pytest) │  │ + ECR Push  │ │
│  └──────────┘  └──────────┘  └──────┬──────┘ │
│                                     │        │
│                            ┌────────▼──────┐ │
│                            │ Terraform     │ │
│                            │ Plan + Apply  │ │
│                            └────────┬──────┘ │
└─────────────────────────────────────┼─────────┘
                                      │
                    ┌─────────────────▼──────────────────┐
                    │         AWS Infrastructure          │
                    │                                     │
                    │  ┌──────────┐    ┌───────────────┐  │
                    │  │  ECR     │    │  RDS          │  │
                    │  │  (images)│    │  PostgreSQL   │  │
                    │  └──────────┘    └───────┬───────┘  │
                    │                          │          │
                    │  ┌───────────────────────▼───────┐  │
                    │  │  ETL Pipeline (S3 → RDS)      │  │
                    │  └───────────────────────────────┘  │
                    │                                     │
                    │  ┌───────────────────────────────┐  │
                    │  │  CloudWatch + Grafana +        │  │
                    │  │  Cost Explorer Dashboard       │  │
                    │  └───────────────────────────────┘  │
                    └─────────────────────────────────────┘
```

---

## 🏗️ What This Project Builds

| Component | Detail |
|---|---|
| GitHub Actions CI | Lint, test, Docker build, Trivy security scan on every push |
| GitHub Actions CD | ECR push + Terraform apply on merge to main |
| OIDC Auth | Keyless AWS authentication — no long-lived credentials in GitHub |
| Docker | Multi-stage build, non-root user, HEALTHCHECK configured |
| ECR | Private container registry with lifecycle policy and scan-on-push |
| RDS PostgreSQL | Encrypted, private subnet, enhanced monitoring, automated backups |
| Database Schema | Normalised 3NF schema with indexes and views |
| ETL Pipeline | Python: extract from S3 → transform → load to RDS |
| CloudWatch Dashboard | EC2, RDS and VPC metrics in one view |
| Cost Report | AWS Cost Explorer FinOps script — daily spend breakdown by service |

---

## 🔐 Security Highlights

- **No AWS credentials in GitHub** — OIDC role with repository-scoped trust
- **Multi-stage Docker build** — minimal attack surface in final image
- **Non-root container user** — principle of least privilege in containers
- **Trivy vulnerability scan** — every image scanned before push to ECR
- **RDS never public** — deployed into private subnet from Repo 1
- **Encrypted storage** — RDS encrypted at rest, gp3 EBS

---

## 📁 Repository Structure

```
aws-devops-data-platform/
│
├── README.md
│
├── .github/
│   └── workflows/
│       ├── ci.yml           # Lint, test, Docker build, Trivy scan
│       └── deploy.yml       # ECR push + Terraform apply on main
│
├── app/
│   ├── app.py               # Flask application (health, metadata endpoints)
│   ├── requirements.txt
│   └── tests/
│       └── test_app.py      # pytest test suite
│
├── docker/
│   └── Dockerfile           # Multi-stage, non-root, with HEALTHCHECK
│
├── terraform/
│   ├── main.tf              # Provider, ECR, OIDC role
│   ├── rds.tf               # RDS PostgreSQL instance
│   └── cloudwatch.tf        # Dashboard and alarms
│
├── sql/
│   ├── schema.sql           # Full 3NF database schema + views
│   └── seed.sql             # Sample data for testing
│
├── scripts/
│   ├── etl/
│   │   └── load.py          # Full ETL pipeline: S3 → transform → RDS
│   └── cost/
│       └── cost_report.py   # FinOps: daily cost breakdown by service
│
├── grafana/
│   └── dashboard.json       # Grafana dashboard export (CloudWatch source)
│
└── screenshots/             # Add deployment screenshots here
```

---

## 🗄️ Database Schema (3NF)

```sql
clients          ←── cloud_resources ←── security_findings
     │                     │
     └──────────── cost_records
```

All tables satisfy Third Normal Form — no transitive dependencies, all non-key attributes depend only on the primary key. Foreign key constraints enforce referential integrity throughout.

---

## 🚀 Setup & Deployment

### 1. Deploy AWS infrastructure
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init && terraform apply
```

### 2. Add GitHub Secrets
```
AWS_ROLE_ARN = <output from terraform>
```

### 3. Push to trigger CI
```bash
git push origin feature/my-change   # triggers CI only
git push origin main                 # triggers CI + deploy
```

### 4. Initialise the database
```bash
psql -h <rds-endpoint> -U dbadmin -d appdb -f sql/schema.sql
psql -h <rds-endpoint> -U dbadmin -d appdb -f sql/seed.sql
```

### 5. Run ETL pipeline
```bash
export DB_PASSWORD=<your-password>
python scripts/etl/load.py --bucket my-bucket --db-host <rds-endpoint>
```

### 6. Run cost report
```bash
python scripts/cost/cost_report.py --days 30
```

---

## 💰 Cost Awareness

| Resource | Cost |
|---|---|
| RDS t3.micro | Free Tier eligible (750hrs/month) |
| ECR | $0.10/GB/month storage |
| GitHub Actions | Free Tier (2,000 mins/month) |
| CloudWatch | Free Tier (10 metrics, 10 alarms) |

---

## 📚 AWS Services Used

`ECR` `RDS` `IAM (OIDC)` `S3` `CloudWatch` `Cost Explorer`
`GitHub Actions` `Docker` `Terraform` `PostgreSQL` `Grafana`

---

## 🔗 Related Projects

- [aws-cloud-infrastructure-security](https://github.com/Lilian-cloudtech/aws-cloud-infrastructure-security) — The VPC and security layer this platform runs on

---

## 👩‍💻 Author

**Lilian Okigweh** — AWS Cloud Engineer | MSc Computing (Cybersecurity & Technology)
[pmnn.co.uk](https://pmnn.co.uk) | [GitHub](https://github.com/Lilian-cloudtech) | [LinkedIn](https://linkedin.com/in/lilian-okigweh)
