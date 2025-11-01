import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from app.main import app
from app.config import settings


@pytest.fixture
def client():
    return TestClient(app)


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_webhook_invalid_secret(client):
    response = client.post(
        "/webhook",
        json={},
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong_secret"}
    )
    assert response.status_code == 403


@patch('app.main.dp.feed_update')
def test_webhook_valid_request(mock_feed_update, client):
    mock_feed_update.return_value = AsyncMock()
    
    update_data = {
        "update_id": 123456,
        "message": {
            "message_id": 1,
            "date": 1234567890,
            "chat": {
                "id": 12345,
                "type": "private"
            },
            "from": {
                "id": 12345,
                "first_name": "Test",
                "is_bot": False
            },
            "text": "/start"
        }
    }
    
    response = client.post(
        "/webhook",
        json=update_data,
        headers={"X-Telegram-Bot-Api-Secret-Token": settings.webhook_secret}
    )
    
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_webhook_missing_secret(client):
    response = client.post("/webhook", json={})
    assert response.status_code == 403
