"""
AWS Cost Report — FinOps Script
=================================
Uses AWS Cost Explorer API to generate a daily cost breakdown by service.
Author: Lilian Okigweh | github.com/Lilian-cloudtech

Usage:
    python scripts/cost/cost_report.py
    python scripts/cost/cost_report.py --days 30 --output report.json
"""

import boto3
import json
import argparse
from datetime import datetime, timedelta

ce = boto3.client("ce", region_name="us-east-1")  # Cost Explorer is global, us-east-1 only


def get_cost_by_service(start_date: str, end_date: str) -> list:
    response = ce.get_cost_and_usage(
        TimePeriod={"Start": start_date, "End": end_date},
        Granularity="MONTHLY",
        Metrics=["UnblendedCost"],
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}]
    )

    results = []
    for period in response["ResultsByTime"]:
        for group in period["Groups"]:
            amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
            if amount > 0.001:  # Skip effectively zero costs
                results.append({
                    "period":  period["TimePeriod"]["Start"],
                    "service": group["Keys"][0],
                    "cost_usd": round(amount, 4),
                    "unit":    group["Metrics"]["UnblendedCost"]["Unit"]
                })

    return sorted(results, key=lambda x: x["cost_usd"], reverse=True)


def generate_report(days: int) -> dict:
    end   = datetime.utcnow().date()
    start = end - timedelta(days=days)

    costs = get_cost_by_service(str(start), str(end))
    total = sum(c["cost_usd"] for c in costs)

    return {
        "report_generated": datetime.utcnow().isoformat(),
        "period_start":     str(start),
        "period_end":       str(end),
        "total_cost_usd":   round(total, 4),
        "breakdown":        costs,
        "top_3_services":   [c["service"] for c in costs[:3]],
        "finops_flag":      "REVIEW_REQUIRED" if total > 10 else "WITHIN_BUDGET"
    }


def print_summary(report: dict):
    print(f"\n{'='*55}")
    print(f"  AWS Cost Report — {report['period_start']} to {report['period_end']}")
    print(f"{'='*55}")
    print(f"  Total spend:  ${report['total_cost_usd']:.4f} USD")
    print(f"  FinOps flag:  {report['finops_flag']}")
    print(f"\n  Top services by cost:")
    for item in report["breakdown"][:10]:
        bar = "█" * min(int(item["cost_usd"] * 10), 30)
        print(f"  {item['service'][:35]:<35} ${item['cost_usd']:>8.4f}  {bar}")
    print(f"{'='*55}\n")


def main():
    parser = argparse.ArgumentParser(description="AWS Cost Report")
    parser.add_argument("--days",   type=int, default=30, help="Number of days to report on")
    parser.add_argument("--output", help="Output JSON file path")
    args = parser.parse_args()

    report = generate_report(args.days)
    print_summary(report)

    if args.output:
        with open(args.output, "w") as f:
            json.dump(report, f, indent=2)
        print(f"Report saved to {args.output}")


if __name__ == "__main__":
    main()
