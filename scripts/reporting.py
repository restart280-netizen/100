#!/usr/bin/env python3
"""Reporting scripts for extracting business metrics from analytics data."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analytics.metrics import MetricsAnalyzer
from analytics.storage.local import LocalStorageBackend


def generate_csv_report(events: list, output_path: Path) -> None:
    """Generate CSV report from events."""

    import csv

    with open(output_path, "w", newline="") as f:
        if not events:
            return

        fieldnames = ["event_id", "event_type", "user_id", "timestamp"]
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")

        writer.writeheader()
        for event in events:
            writer.writerow(event)

    print(f"CSV report saved to: {output_path}")


def generate_summary_report(analyzer: MetricsAnalyzer, output_path: Path) -> None:
    """Generate human-readable summary report."""

    report = analyzer.get_full_report()

    lines = [
        "BUSINESS METRICS SUMMARY",
        "=" * 60,
        f"Generated: {datetime.utcnow().isoformat()}",
        "",
        "KEY METRICS",
        "-" * 60,
        f"Total Events: {report['summary']['total_events']}",
        f"Unique Users: {report['summary']['unique_users']}",
        f"Total Registrations: {report['registrations']['total_registrations']}",
        f"Total Conversions: {report['conversions']['total_conversions']}",
        f"Conversion Rate: {report['conversions']['conversion_rate'] * 100:.2f}%",
        f"Total Revenue: ${report['conversions']['total_revenue']:.2f}",
        f"Average Order Value: ${report['conversions']['average_order_value']:.2f}",
        "",
        "ROI METRICS",
        "-" * 60,
        f"Total Revenue: ${report['roi']['total_revenue']:.2f}",
        f"Total Spend: ${report['roi']['total_spend']:.2f}",
    ]

    roi_ratio = report["roi"]["roi_ratio"]
    roi_str = f"{roi_ratio:.4f}" if roi_ratio != float("inf") else "∞"
    lines.append(f"ROI Ratio: {roi_str}")

    with open(output_path, "w") as f:
        f.write("\n".join(lines))

    print(f"Summary report saved to: {output_path}")
    print("\n" + "\n".join(lines))


def main():
    parser = argparse.ArgumentParser(
        description="Generate reports from analytics events"
    )
    parser.add_argument(
        "--format",
        choices=["json", "csv", "summary", "all"],
        default="summary",
        help="Output format",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("metrics_output"),
        help="Output directory for reports",
    )
    parser.add_argument(
        "--events-file",
        type=Path,
        default=Path("data/events.jsonl"),
        help="Path to events file",
    )

    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    storage = LocalStorageBackend(args.events_file)
    events = storage.retrieve_all()

    if not events:
        print("No events found in storage.")
        sys.exit(1)

    analyzer = MetricsAnalyzer(events)

    if args.format in ("json", "all"):
        report = analyzer.get_full_report()
        json_path = args.output_dir / "metrics_report.json"
        with open(json_path, "w") as f:
            json.dump(report, f, indent=2)
        print(f"JSON report saved to: {json_path}")

    if args.format in ("csv", "all"):
        csv_path = args.output_dir / "events.csv"
        generate_csv_report(events, csv_path)

    if args.format in ("summary", "all"):
        summary_path = args.output_dir / "summary.txt"
        generate_summary_report(analyzer, summary_path)


if __name__ == "__main__":
    main()
