#!/bin/bash

# Demo script to test local Telegram bot webhook
# This demonstrates that a simulated Telegram update triggers the FastAPI endpoint

echo "========================================="
echo "Telegram Bot Webhook Demo"
echo "========================================="
echo ""

# Start the FastAPI server in the background
echo "1. Starting FastAPI server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 > demo_server.log 2>&1 &
SERVER_PID=$!
sleep 3

echo "   Server started (PID: $SERVER_PID)"
echo ""

# Check health endpoint
echo "2. Checking health endpoint..."
curl -s http://localhost:8000/health
echo ""
echo ""

# Send a simulated /start command
echo "3. Sending simulated /start command..."
curl -s -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Telegram-Bot-Api-Secret-Token: test_secret" \
  -d '{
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
        "first_name": "Demo",
        "last_name": "User",
        "is_bot": false
      },
      "text": "/start"
    }
  }' | jq .
echo ""

# Send a simulated fallback message
echo "4. Sending simulated fallback message..."
curl -s -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Telegram-Bot-Api-Secret-Token: test_secret" \
  -d '{
    "update_id": 123457,
    "message": {
      "message_id": 2,
      "date": 1234567890,
      "chat": {
        "id": 12345,
        "type": "private"
      },
      "from": {
        "id": 12345,
        "first_name": "Demo",
        "is_bot": false
      },
      "text": "Hello bot!"
    }
  }' | jq .
echo ""

# Show server logs
echo "5. Server logs:"
echo "----------------------------------------"
tail -n 20 demo_server.log
echo "----------------------------------------"
echo ""

# Clean up
echo "6. Cleaning up..."
kill $SERVER_PID 2>/dev/null
rm -f demo_server.log

echo ""
echo "Demo complete!"
echo ""
echo "Note: The bot will try to send responses via Telegram API,"
echo "which will fail with 'Unauthorized' because we're using a test token."
echo "In production, use a real bot token from @BotFather."
