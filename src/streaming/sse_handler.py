import json
import asyncio
from typing import AsyncGenerator
from sse_starlette.sse import EventSourceResponse


class SSEHandler:
    @staticmethod
    async def create_event_stream(
        data_generator: AsyncGenerator,
        timeout: float = 30.0
    ) -> EventSourceResponse:
        async def event_generator():
            try:
                async for item in data_generator:
                    yield {
                        "event": item.get("type", "message"),
                        "data": json.dumps(item.get("data", {})),
                        "id": item.get("id", ""),
                        "retry": 5000
                    }
            except asyncio.TimeoutError:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": "Stream timeout"}),
                }
            except Exception as e:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": str(e)}),
                }
        
        return EventSourceResponse(event_generator())
    
    @staticmethod
    async def wrap_generator_with_timeout(
        generator: AsyncGenerator,
        timeout: float
    ) -> AsyncGenerator:
        start_time = asyncio.get_event_loop().time()
        try:
            async for item in generator:
                elapsed = asyncio.get_event_loop().time() - start_time
                if elapsed > timeout:
                    yield {
                        "type": "error",
                        "data": {"error": "Request timeout exceeded"},
                    }
                    break
                yield item
        except asyncio.TimeoutError:
            yield {
                "type": "error",
                "data": {"error": "Request timeout exceeded"},
            }
