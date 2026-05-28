-- ============================================================
-- AWS Portfolio Database Schema
-- Normalised to Third Normal Form (3NF)
-- Author: Lilian Okigweh | github.com/Lilian-cloudtech
-- ============================================================

-- Drop existing tables (for re-runs)
DROP TABLE IF EXISTS security_findings CASCADE;
DROP TABLE IF EXISTS cost_records CASCADE;
DROP TABLE IF EXISTS cloud_resources CASCADE;
DROP TABLE IF EXISTS clients CASCADE;
DROP TABLE IF EXISTS resource_types CASCADE;
DROP TABLE IF EXISTS severity_levels CASCADE;

-- ─── Reference Tables ──────────────────────────────────────────────────────

CREATE TABLE resource_types (
    type_id     SERIAL PRIMARY KEY,
    type_name   VARCHAR(50) UNIQUE NOT NULL,  -- ec2, rds, s3, lambda, etc.
    description TEXT
);

CREATE TABLE severity_levels (
    severity_id   SERIAL PRIMARY KEY,
    severity_name VARCHAR(20) UNIQUE NOT NULL, -- LOW, MEDIUM, HIGH, CRITICAL
    numeric_value INTEGER NOT NULL,
    colour_hex    VARCHAR(7)
);

INSERT INTO severity_levels (severity_name, numeric_value, colour_hex) VALUES
    ('LOW',      1,  '#28a745'),
    ('MEDIUM',   5,  '#ffc107'),
    ('HIGH',     8,  '#fd7e14'),
    ('CRITICAL', 10, '#dc3545');

INSERT INTO resource_types (type_name, description) VALUES
    ('ec2',        'Amazon EC2 virtual machine'),
    ('rds',        'Amazon RDS managed database'),
    ('s3',         'Amazon S3 storage bucket'),
    ('lambda',     'AWS Lambda function'),
    ('vpc',        'Amazon VPC'),
    ('iam_user',   'IAM User identity'),
    ('iam_role',   'IAM Role'),
    ('cloudfront', 'CloudFront distribution');

-- ─── Clients ───────────────────────────────────────────────────────────────

CREATE TABLE clients (
    client_id   SERIAL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    sector      VARCHAR(100),           -- construction, telecoms, life sciences
    region      VARCHAR(100),
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Cloud Resources ───────────────────────────────────────────────────────
-- Normalised: type info in resource_types, no client data repeated

CREATE TABLE cloud_resources (
    resource_id     SERIAL PRIMARY KEY,
    client_id       INTEGER NOT NULL REFERENCES clients(client_id) ON DELETE CASCADE,
    type_id         INTEGER NOT NULL REFERENCES resource_types(type_id),
    resource_arn    VARCHAR(500) UNIQUE NOT NULL,
    resource_name   VARCHAR(255),
    aws_region      VARCHAR(50) NOT NULL,
    account_id      VARCHAR(20),
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Cost Records ──────────────────────────────────────────────────────────

CREATE TABLE cost_records (
    cost_id         SERIAL PRIMARY KEY,
    resource_id     INTEGER REFERENCES cloud_resources(resource_id),
    client_id       INTEGER NOT NULL REFERENCES clients(client_id),
    period_start    DATE NOT NULL,
    period_end      DATE NOT NULL,
    amount_usd      NUMERIC(12, 6) NOT NULL,
    currency        VARCHAR(5) DEFAULT 'USD',
    service_name    VARCHAR(100),
    recorded_at     TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Security Findings ─────────────────────────────────────────────────────

CREATE TABLE security_findings (
    finding_id      SERIAL PRIMARY KEY,
    resource_id     INTEGER REFERENCES cloud_resources(resource_id),
    client_id       INTEGER NOT NULL REFERENCES clients(client_id),
    finding_type    VARCHAR(200) NOT NULL,  -- GuardDuty finding type
    severity_id     INTEGER REFERENCES severity_levels(severity_id),
    risk_score      NUMERIC(4, 2),          -- Weighted score from dissertation framework
    title           TEXT,
    description     TEXT,
    guardduty_id    VARCHAR(500) UNIQUE,    -- Original GuardDuty finding ID
    detected_at     TIMESTAMPTZ DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ,
    is_resolved     BOOLEAN DEFAULT FALSE
);

-- ─── Indexes ───────────────────────────────────────────────────────────────

CREATE INDEX idx_resources_client      ON cloud_resources(client_id);
CREATE INDEX idx_resources_type        ON cloud_resources(type_id);
CREATE INDEX idx_resources_region      ON cloud_resources(aws_region);
CREATE INDEX idx_findings_client       ON security_findings(client_id);
CREATE INDEX idx_findings_severity     ON security_findings(severity_id);
CREATE INDEX idx_findings_resource     ON security_findings(resource_id);
CREATE INDEX idx_findings_resolved     ON security_findings(is_resolved);
CREATE INDEX idx_findings_detected     ON security_findings(detected_at);
CREATE INDEX idx_costs_client          ON cost_records(client_id);
CREATE INDEX idx_costs_period          ON cost_records(period_start, period_end);

-- ─── Useful Views ──────────────────────────────────────────────────────────

CREATE VIEW v_active_findings AS
SELECT
    f.finding_id,
    c.name          AS client_name,
    c.sector,
    r.resource_arn,
    rt.type_name    AS resource_type,
    f.finding_type,
    sl.severity_name AS severity,
    f.risk_score,
    f.title,
    f.detected_at
FROM security_findings f
JOIN clients c           ON f.client_id  = c.client_id
JOIN cloud_resources r   ON f.resource_id = r.resource_id
JOIN resource_types rt   ON r.type_id    = rt.type_id
JOIN severity_levels sl  ON f.severity_id = sl.severity_id
WHERE f.is_resolved = FALSE
ORDER BY sl.numeric_value DESC, f.detected_at DESC;

CREATE VIEW v_cost_summary AS
SELECT
    c.name          AS client_name,
    cr.service_name,
    cr.period_start,
    SUM(cr.amount_usd) AS total_cost_usd
FROM cost_records cr
JOIN clients c ON cr.client_id = c.client_id
GROUP BY c.name, cr.service_name, cr.period_start
ORDER BY cr.period_start DESC, total_cost_usd DESC;
