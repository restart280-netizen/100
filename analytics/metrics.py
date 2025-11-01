"""Business metrics calculations and aggregations."""

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


class ConversionFunnel:
    """Track and calculate conversion funnel metrics."""

    def __init__(self):
        self.stages = ["registration", "product_view", "checkout", "conversion"]
        self.user_stages: Dict[str, List[str]] = defaultdict(list)

    def add_event(self, user_id: str, event_type: str) -> None:
        """Add an event to the funnel tracking."""

        if event_type in self.stages:
            if event_type not in self.user_stages[user_id]:
                self.user_stages[user_id].append(event_type)

    def calculate_conversion_rate(self) -> float:
        """Calculate overall conversion rate (conversions / registrations)."""

        registrations = sum(
            1 for stages in self.user_stages.values() if "registration" in stages
        )
        conversions = sum(
            1 for stages in self.user_stages.values() if "conversion" in stages
        )

        if registrations == 0:
            return 0.0

        return round(conversions / registrations, 4)

    def calculate_stage_dropoff(self) -> Dict[str, float]:
        """Calculate dropoff rates between funnel stages."""

        stage_counts = defaultdict(int)
        for stages in self.user_stages.values():
            for stage in stages:
                stage_counts[stage] += 1

        dropoff = {}
        for i in range(len(self.stages) - 1):
            current = self.stages[i]
            next_stage = self.stages[i + 1]

            current_count = stage_counts[current]
            next_count = stage_counts[next_stage]

            if current_count > 0:
                retention_rate = next_count / current_count
                dropoff[f"{current}_to_{next_stage}"] = round(1 - retention_rate, 4)
            else:
                dropoff[f"{current}_to_{next_stage}"] = 0.0

        return dropoff

    def get_funnel_summary(self) -> Dict[str, Any]:
        """Get a comprehensive funnel summary."""

        stage_counts = defaultdict(int)
        for stages in self.user_stages.values():
            for stage in stages:
                stage_counts[stage] += 1

        return {
            "conversion_rate": self.calculate_conversion_rate(),
            "stage_counts": dict(stage_counts),
            "dropoff_rates": self.calculate_stage_dropoff(),
            "total_users": len(self.user_stages),
        }


class MetricsAnalyzer:
    """Analyze business metrics from analytics events."""

    def __init__(self, events: List[Dict[str, Any]]):
        self.events = events
        self.funnel = ConversionFunnel()
        self._populate_funnel()

    def _populate_funnel(self) -> None:
        """Populate the conversion funnel with events."""

        for event in self.events:
            user_id = event.get("user_id", "")
            event_type = event.get("event_type", "")
            self.funnel.add_event(user_id, event_type)

    def get_registration_metrics(self) -> Dict[str, Any]:
        """Calculate registration-related metrics."""

        registration_events = [
            e for e in self.events if e.get("event_type") == "registration"
        ]

        channels = defaultdict(int)
        for event in registration_events:
            channel = event.get("metadata", {}).get("channel", "unknown")
            channels[channel] += 1

        return {
            "total_registrations": len(registration_events),
            "by_channel": dict(channels),
        }

    def get_conversion_metrics(self) -> Dict[str, Any]:
        """Calculate conversion-related metrics."""

        conversion_events = [
            e for e in self.events if e.get("event_type") == "conversion"
        ]

        total_revenue = sum(
            e.get("metadata", {}).get("order_value", 0.0) for e in conversion_events
        )

        avg_order_value = (
            round(total_revenue / len(conversion_events), 2)
            if conversion_events
            else 0.0
        )

        return {
            "total_conversions": len(conversion_events),
            "total_revenue": round(total_revenue, 2),
            "average_order_value": avg_order_value,
            "conversion_rate": self.funnel.calculate_conversion_rate(),
        }

    def get_roi_metrics(self) -> Dict[str, Any]:
        """Calculate ROI metrics."""

        roi_events = [e for e in self.events if e.get("event_type") == "roi"]

        total_revenue = sum(
            e.get("metadata", {}).get("revenue", 0.0) for e in roi_events
        )
        total_spend = sum(e.get("metadata", {}).get("spend", 0.0) for e in roi_events)

        roi_ratio = (
            round(total_revenue / total_spend, 4) if total_spend > 0 else float("inf")
        )

        campaigns = defaultdict(lambda: {"revenue": 0.0, "spend": 0.0})
        for event in roi_events:
            campaign = event.get("metadata", {}).get("campaign", "unknown")
            campaigns[campaign]["revenue"] += event.get("metadata", {}).get(
                "revenue", 0.0
            )
            campaigns[campaign]["spend"] += event.get("metadata", {}).get("spend", 0.0)

        campaign_roi = {}
        for campaign, data in campaigns.items():
            if data["spend"] > 0:
                campaign_roi[campaign] = round(data["revenue"] / data["spend"], 4)
            else:
                campaign_roi[campaign] = float("inf")

        return {
            "total_revenue": round(total_revenue, 2),
            "total_spend": round(total_spend, 2),
            "roi_ratio": roi_ratio,
            "by_campaign": campaign_roi,
        }

    def get_full_report(self) -> Dict[str, Any]:
        """Generate a comprehensive metrics report."""

        return {
            "summary": {
                "total_events": len(self.events),
                "unique_users": len(set(e.get("user_id") for e in self.events)),
            },
            "registrations": self.get_registration_metrics(),
            "conversions": self.get_conversion_metrics(),
            "roi": self.get_roi_metrics(),
            "funnel": self.funnel.get_funnel_summary(),
        }
