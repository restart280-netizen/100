import logging
import time
from fastapi import FastAPI, Request
from redis import Redis
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Bot Service")

redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis_client = Redis.from_url(redis_url)

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "bot"}

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    logger.info(f"Received webhook: {data}")
    redis_client.lpush("bot_messages", str(data))
    return {"status": "received"}

@app.get("/")
async def root():
    return {"service": "bot", "version": "0.1.0"}

def main():
    import uvicorn
    port = int(os.getenv("BOT_PORT", "8001"))
    uvicorn.run(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    main()
