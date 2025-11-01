"""Tests for analytics event definitions."""

import pytest
from analytics.events import (
    CheckoutEvent,
    ConversionEvent,
    EventType,
    ProductViewEvent,
    RegistrationEvent,
    ROIEvent,
)


def test_registration_event():
    event = RegistrationEvent(user_id="user-123", channel="organic")

    assert event.event_type == EventType.REGISTRATION
    assert event.user_id == "user-123"
    assert event.metadata["channel"] == "organic"

    event_dict = event.to_dict()
    assert event_dict["event_type"] == "registration"
    assert event_dict["user_id"] == "user-123"


def test_product_view_event():
    event = ProductViewEvent(user_id="user-123", product_id="prod-456")

    assert event.event_type == EventType.PRODUCT_VIEW
    assert event.metadata["product_id"] == "prod-456"


def test_checkout_event():
    event = CheckoutEvent(user_id="user-123", cart_value=99.99)

    assert event.event_type == EventType.CHECKOUT
    assert event.metadata["cart_value"] == 99.99


def test_conversion_event():
    event = ConversionEvent(user_id="user-123", order_value=149.99, currency="USD")

    assert event.event_type == EventType.CONVERSION
    assert event.metadata["order_value"] == 149.99
    assert event.metadata["currency"] == "USD"


def test_roi_event():
    event = ROIEvent(user_id="user-123", revenue=200.0, spend=50.0, campaign="test")

    assert event.event_type == EventType.ROI
    assert event.metadata["revenue"] == 200.0
    assert event.metadata["spend"] == 50.0
    assert event.metadata["campaign"] == "test"
    assert event.metadata["roi"] == 4.0


def test_roi_event_zero_spend():
    event = ROIEvent(user_id="user-123", revenue=100.0, spend=0.0)

    assert event.metadata["roi"] == float("inf")


def test_event_id_unique():
    event1 = RegistrationEvent(user_id="user-1")
    event2 = RegistrationEvent(user_id="user-1")

    assert event1.event_id != event2.event_id
