import logging
import time
from redis import Redis
from sqlalchemy import create_engine, text
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting ingest service...")
    
    database_url = os.getenv("DATABASE_URL", "postgresql://user:password@postgres:5432/appdb")
    redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    
    engine = create_engine(database_url)
    redis_client = Redis.from_url(redis_url)
    
    while True:
        try:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                logger.info(f"Database connection OK: {result.fetchone()}")
            
            redis_client.ping()
            logger.info("Redis connection OK")
            
            logger.info("Ingest service processing data...")
            time.sleep(30)
        except Exception as e:
            logger.error(f"Error in ingest service: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
