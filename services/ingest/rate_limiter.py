import asyncio
import time
from typing import Optional


class RateLimiter:
    def __init__(self, rate: float, burst: Optional[int] = None):
        self.rate = rate
        self.burst = burst or int(rate * 2)
        self.tokens = float(self.burst)
        self.last_update = time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self, tokens: int = 1) -> None:
        async with self.lock:
            while True:
                now = time.monotonic()
                elapsed = now - self.last_update
                self.last_update = now
                
                self.tokens = min(self.burst, self.tokens + elapsed * self.rate)
                
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return
                
                wait_time = (tokens - self.tokens) / self.rate
                await asyncio.sleep(wait_time)
