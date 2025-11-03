import logging
import time
from celery import Celery
from redis import Redis
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
app = Celery("worker", broker=redis_url, backend=redis_url)

@app.task
def process_task(data):
    logger.info(f"Processing task with data: {data}")
    time.sleep(2)
    return {"status": "completed", "data": data}

def main():
    logger.info("Starting worker service...")
    redis_client = Redis.from_url(redis_url)
    
    while True:
        try:
            redis_client.ping()
            logger.info("Worker service running...")
            time.sleep(30)
        except Exception as e:
            logger.error(f"Error in worker service: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
