#!/usr/bin/env python3
"""Generate analytics dashboards from stored events."""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analytics.metrics import MetricsAnalyzer
from analytics.storage.local import LocalStorageBackend


def generate_text_dashboard(report: dict) -> str:
    """Generate a text-based dashboard from metrics report."""

    lines = [
        "=" * 80,
        "BUSINESS METRICS DASHBOARD",
        "=" * 80,
        f"Generated: {datetime.utcnow().isoformat()}",
        "",
        "SUMMARY",
        "-" * 80,
        f"Total Events: {report['summary']['total_events']}",
        f"Unique Users: {report['summary']['unique_users']}",
        "",
        "REGISTRATIONS",
        "-" * 80,
        f"Total Registrations: {report['registrations']['total_registrations']}",
    ]

    if report["registrations"]["by_channel"]:
        lines.append("By Channel:")
        for channel, count in report["registrations"]["by_channel"].items():
            lines.append(f"  - {channel}: {count}")

    lines.extend(
        [
            "",
            "CONVERSIONS",
            "-" * 80,
            f"Total Conversions: {report['conversions']['total_conversions']}",
            f"Conversion Rate: {report['conversions']['conversion_rate'] * 100:.2f}%",
            f"Total Revenue: ${report['conversions']['total_revenue']:.2f}",
            f"Average Order Value: ${report['conversions']['average_order_value']:.2f}",
        ]
    )

    lines.extend(
        [
            "",
            "CONVERSION FUNNEL",
            "-" * 80,
            f"Total Users in Funnel: {report['funnel']['total_users']}",
        ]
    )

    if report["funnel"]["stage_counts"]:
        lines.append("Stage Counts:")
        for stage, count in report["funnel"]["stage_counts"].items():
            lines.append(f"  - {stage}: {count}")

    if report["funnel"]["dropoff_rates"]:
        lines.append("")
        lines.append("Dropoff Rates:")
        for transition, rate in report["funnel"]["dropoff_rates"].items():
            lines.append(f"  - {transition}: {rate * 100:.2f}%")

    lines.extend(
        [
            "",
            "ROI METRICS",
            "-" * 80,
            f"Total Revenue: ${report['roi']['total_revenue']:.2f}",
            f"Total Spend: ${report['roi']['total_spend']:.2f}",
        ]
    )

    roi = report["roi"]["roi_ratio"]
    roi_str = f"{roi:.4f}" if roi != float("inf") else "∞"
    lines.append(f"ROI Ratio: {roi_str}")

    if report["roi"]["by_campaign"]:
        lines.append("")
        lines.append("By Campaign:")
        for campaign, roi_value in report["roi"]["by_campaign"].items():
            roi_str = f"{roi_value:.4f}" if roi_value != float("inf") else "∞"
            lines.append(f"  - {campaign}: {roi_str}")

    lines.extend(["", "=" * 80])

    return "\n".join(lines)


def generate_html_dashboard(report: dict) -> str:
    """Generate an HTML dashboard from metrics report."""

    conversion_rate = report["conversions"]["conversion_rate"] * 100
    conversion_color = "green" if conversion_rate >= 15 else "orange"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Business Metrics Dashboard</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
        }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .metric-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .metric-label {{
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }}
        .metric-value {{
            font-size: 32px;
            font-weight: bold;
            color: #333;
        }}
        .metric-value.success {{
            color: green;
        }}
        .metric-value.warning {{
            color: orange;
        }}
        .section {{
            background: white;
            padding: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }}
        .section h2 {{
            margin: 0 0 20px 0;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        .data-list {{
            list-style: none;
            padding: 0;
        }}
        .data-list li {{
            padding: 10px;
            border-bottom: 1px solid #eee;
        }}
        .data-list li:last-child {{
            border-bottom: none;
        }}
        .timestamp {{
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Business Metrics Dashboard</h1>
            <div class="timestamp">Generated: {datetime.utcnow().isoformat()}</div>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-label">Total Events</div>
                <div class="metric-value">{report['summary']['total_events']}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Unique Users</div>
                <div class="metric-value">{report['summary']['unique_users']}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Conversion Rate</div>
                <div class="metric-value {conversion_color}">{conversion_rate:.2f}%</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Total Revenue</div>
                <div class="metric-value success">${report['conversions']['total_revenue']:.2f}</div>
            </div>
        </div>

        <div class="section">
            <h2>Registrations</h2>
            <p><strong>Total:</strong> {report['registrations']['total_registrations']}</p>
            <ul class="data-list">
"""

    for channel, count in report["registrations"]["by_channel"].items():
        html += f"                <li><strong>{channel}:</strong> {count}</li>\n"

    roi_ratio_str = (
        f"{report['roi']['roi_ratio']:.4f}"
        if report["roi"]["roi_ratio"] != float("inf")
        else "∞"
    )

    html += f"""            </ul>
        </div>

        <div class="section">
            <h2>Conversion Funnel</h2>
            <ul class="data-list">
"""

    for stage, count in report["funnel"]["stage_counts"].items():
        html += f"                <li><strong>{stage}:</strong> {count} users</li>\n"

    html += """            </ul>
        </div>

        <div class="section">
            <h2>ROI Metrics</h2>
            <p><strong>Total Revenue:</strong> ${:.2f}</p>
            <p><strong>Total Spend:</strong> ${:.2f}</p>
            <p><strong>ROI Ratio:</strong> {}</p>
        </div>
    </div>
</body>
</html>
""".format(
        report["roi"]["total_revenue"], report["roi"]["total_spend"], roi_ratio_str
    )

    return html


def main():
    storage = LocalStorageBackend()
    events = storage.retrieve_all()

    if not events:
        print("No events found. Please run the simulation first.")
        sys.exit(1)

    analyzer = MetricsAnalyzer(events)
    report = analyzer.get_full_report()

    output_dir = Path(__file__).resolve().parent.parent / "dashboards_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "metrics_report.json"
    with open(json_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"JSON report saved to: {json_path}")

    text_dashboard = generate_text_dashboard(report)
    text_path = output_dir / "dashboard.txt"
    with open(text_path, "w") as f:
        f.write(text_dashboard)
    print(f"Text dashboard saved to: {text_path}")

    html_dashboard = generate_html_dashboard(report)
    html_path = output_dir / "dashboard.html"
    with open(html_path, "w") as f:
        f.write(html_dashboard)
    print(f"HTML dashboard saved to: {html_path}")

    print("\n" + text_dashboard)


if __name__ == "__main__":
    main()
