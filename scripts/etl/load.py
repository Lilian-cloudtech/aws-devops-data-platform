"""
ETL Pipeline — Extract, Transform, Load
=========================================
Extracts raw JSON data from S3, transforms and normalises it,
then loads into RDS PostgreSQL.
Author: Lilian Okigweh | github.com/Lilian-cloudtech

Usage:
    python scripts/etl/load.py --db-host <rds-endpoint> --bucket <s3-bucket>
"""

import boto3
import psycopg2
import json
import os
import argparse
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

s3 = boto3.client("s3")


def extract_from_s3(bucket: str, prefix: str = "raw/") -> list:
    """Extract all JSON files from S3 prefix."""
    logger.info("Extracting from s3://%s/%s", bucket, prefix)
    records = []

    response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
    for obj in response.get("Contents", []):
        if obj["Key"].endswith(".json"):
            body = s3.get_object(Bucket=bucket, Key=obj["Key"])["Body"].read()
            data = json.loads(body)
            records.extend(data if isinstance(data, list) else [data])
            logger.info("Extracted %s", obj["Key"])

    logger.info("Total records extracted: %d", len(records))
    return records


def transform(records: list) -> list:
    """
    Transform and normalise raw records.
    - Strips null values
    - Normalises region names
    - Validates required fields
    - Casts types
    """
    transformed = []
    skipped = 0

    region_map = {
        "eu-west-1":  "eu-west-1",
        "us-east-1":  "us-east-1",
        "eu-west-2":  "eu-west-2",
        "london":     "eu-west-2",
        "ireland":    "eu-west-1",
    }

    for record in records:
        # Validate required fields
        if not record.get("resource_arn") or not record.get("client_name"):
            logger.warning("Skipping record — missing required fields: %s", record)
            skipped += 1
            continue

        # Normalise region
        raw_region = str(record.get("region", "")).lower().strip()
        region = region_map.get(raw_region, raw_region)

        transformed.append({
            "client_name":   str(record["client_name"]).strip(),
            "sector":        str(record.get("sector", "unknown")).strip(),
            "resource_arn":  str(record["resource_arn"]).strip(),
            "resource_name": str(record.get("resource_name", "")).strip(),
            "resource_type": str(record.get("resource_type", "ec2")).lower().strip(),
            "aws_region":    region,
            "account_id":    str(record.get("account_id", "")).strip(),
        })

    logger.info("Transformed: %d records, skipped: %d", len(transformed), skipped)
    return transformed


def load_to_rds(records: list, db_host: str, db_name: str = "appdb",
                db_user: str = "dbadmin", db_password: str = None):
    """Load transformed records into RDS PostgreSQL."""

    if not db_password:
        db_password = os.environ.get("DB_PASSWORD")
        if not db_password:
            raise ValueError("DB_PASSWORD environment variable not set")

    conn = psycopg2.connect(
        host=db_host,
        dbname=db_name,
        user=db_user,
        password=db_password,
        sslmode="require",
        connect_timeout=10
    )

    inserted = 0
    skipped = 0

    try:
        with conn:
            with conn.cursor() as cur:
                for record in records:
                    # Upsert client
                    cur.execute("""
                        INSERT INTO clients (name, sector)
                        VALUES (%s, %s)
                        ON CONFLICT DO NOTHING
                        RETURNING client_id
                    """, (record["client_name"], record["sector"]))

                    result = cur.fetchone()
                    if result:
                        client_id = result[0]
                    else:
                        cur.execute("SELECT client_id FROM clients WHERE name = %s",
                                    (record["client_name"],))
                        client_id = cur.fetchone()[0]

                    # Get resource type ID
                    cur.execute("SELECT type_id FROM resource_types WHERE type_name = %s",
                                (record["resource_type"],))
                    type_row = cur.fetchone()
                    if not type_row:
                        logger.warning("Unknown resource type: %s — skipping", record["resource_type"])
                        skipped += 1
                        continue
                    type_id = type_row[0]

                    # Upsert resource
                    cur.execute("""
                        INSERT INTO cloud_resources
                            (client_id, type_id, resource_arn, resource_name, aws_region, account_id)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (resource_arn) DO UPDATE
                            SET resource_name = EXCLUDED.resource_name,
                                aws_region    = EXCLUDED.aws_region
                    """, (
                        client_id,
                        type_id,
                        record["resource_arn"],
                        record["resource_name"],
                        record["aws_region"],
                        record["account_id"],
                    ))
                    inserted += 1

        logger.info("Load complete — inserted/updated: %d, skipped: %d", inserted, skipped)

    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="ETL Pipeline — S3 to RDS")
    parser.add_argument("--bucket",   required=True, help="S3 bucket name")
    parser.add_argument("--prefix",   default="raw/", help="S3 key prefix")
    parser.add_argument("--db-host",  required=True, help="RDS endpoint")
    parser.add_argument("--db-name",  default="appdb")
    parser.add_argument("--db-user",  default="dbadmin")
    args = parser.parse_args()

    logger.info("Starting ETL pipeline: %s", datetime.utcnow().isoformat())

    raw     = extract_from_s3(args.bucket, args.prefix)
    cleaned = transform(raw)
    load_to_rds(cleaned, args.db_host, args.db_name, args.db_user)

    logger.info("ETL pipeline complete")


if __name__ == "__main__":
    main()
