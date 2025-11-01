#!/usr/bin/env python3
import httpx
import sys
import asyncio


async def send_update(message_text: str = "/start", webhook_url: str = "http://localhost:8000/webhook", secret: str = "test_secret"):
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
                "last_name": "User",
                "username": "testuser",
                "is_bot": False
            },
            "text": message_text
        }
    }
    
    headers = {
        "X-Telegram-Bot-Api-Secret-Token": secret,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(webhook_url, json=update_data, headers=headers)
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json()}")
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    message = sys.argv[1] if len(sys.argv) > 1 else "/start"
    print(f"Sending message: {message}")
    asyncio.run(send_update(message))
