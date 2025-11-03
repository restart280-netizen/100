import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from redis import Redis
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="API Service")

database_url = os.getenv("DATABASE_URL", "postgresql://user:password@postgres:5432/appdb")
redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")

engine = create_engine(database_url)
redis_client = Redis.from_url(redis_url)

class Item(BaseModel):
    name: str
    value: str

@app.get("/health")
async def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        redis_client.ping()
        return {"status": "healthy", "service": "api", "database": "connected", "redis": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

@app.get("/")
async def root():
    return {"service": "api", "version": "0.1.0"}

@app.post("/items")
async def create_item(item: Item):
    logger.info(f"Creating item: {item}")
    redis_client.lpush("items", f"{item.name}:{item.value}")
    return {"status": "created", "item": item}

@app.get("/items")
async def list_items():
    items = redis_client.lrange("items", 0, -1)
    return {"items": [item.decode() for item in items]}

def main():
    import uvicorn
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    main()
