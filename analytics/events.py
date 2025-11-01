"""Definitions for analytics events captured by the business metrics pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
from uuid import uuid4


class EventType(str, Enum):
    """Enumeration of the supported product analytics events."""

    REGISTRATION = "registration"
    PRODUCT_VIEW = "product_view"
    CHECKOUT = "checkout"
    CONVERSION = "conversion"
    ROI = "roi"


@dataclass
class AnalyticsEvent:
    """Base event captured by the emitter."""

    user_id: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: EventType = field(init=False)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the event into a JSON serialisable dictionary."""

        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "user_id": self.user_id,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class RegistrationEvent(AnalyticsEvent):
    """Event emitted when a user completes a registration."""

    channel: str = "organic"

    def __post_init__(self) -> None:
        self.event_type = EventType.REGISTRATION
        self.metadata.setdefault("channel", self.channel)


@dataclass
class ProductViewEvent(AnalyticsEvent):
    """Event emitted when a user views a product."""

    product_id: str = "unknown"

    def __post_init__(self) -> None:
        self.event_type = EventType.PRODUCT_VIEW
        self.metadata.setdefault("product_id", self.product_id)


@dataclass
class CheckoutEvent(AnalyticsEvent):
    """Event emitted when a user begins the checkout process."""

    cart_value: float = 0.0

    def __post_init__(self) -> None:
        self.event_type = EventType.CHECKOUT
        self.metadata.setdefault("cart_value", round(self.cart_value, 2))


@dataclass
class ConversionEvent(AnalyticsEvent):
    """Event emitted when a user successfully converts (e.g. completes purchase)."""

    order_value: float = 0.0
    currency: str = "USD"

    def __post_init__(self) -> None:
        self.event_type = EventType.CONVERSION
        self.metadata.setdefault("order_value", round(self.order_value, 2))
        self.metadata.setdefault("currency", self.currency)


@dataclass
class ROIEvent(AnalyticsEvent):
    """Event emitted to track return on investment for an acquisition channel."""

    revenue: float = 0.0
    spend: float = 0.0
    campaign: Optional[str] = None

    def __post_init__(self) -> None:
        self.event_type = EventType.ROI
        self.metadata.setdefault("revenue", round(self.revenue, 2))
        self.metadata.setdefault("spend", round(self.spend, 2))
        if self.campaign:
            self.metadata.setdefault("campaign", self.campaign)
        self.metadata.setdefault("roi", self._calculate_roi())

    def _calculate_roi(self) -> float:
        if self.metadata.get("spend", 0.0) == 0:
            return float("inf") if self.metadata.get("revenue", 0.0) > 0 else 0.0
        return round(self.metadata["revenue"] / self.metadata["spend"], 4)
