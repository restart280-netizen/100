from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
import time
import logging
import html

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, rate_limit: int = 10, period: int = 60):
        self.rate_limit = rate_limit
        self.period = period
        self.user_requests: Dict[int, list] = {}
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        if isinstance(event, Message):
            user_id = event.from_user.id if event.from_user else None
            
            if user_id:
                current_time = time.time()
                
                if user_id not in self.user_requests:
                    self.user_requests[user_id] = []
                
                self.user_requests[user_id] = [
                    req_time for req_time in self.user_requests[user_id]
                    if current_time - req_time < self.period
                ]
                
                if len(self.user_requests[user_id]) >= self.rate_limit:
                    logger.warning(f"Rate limit exceeded for user {user_id}")
                    await event.answer("Rate limit exceeded. Please try again later.")
                    return
                
                self.user_requests[user_id].append(current_time)
        
        return await handler(event, data)


class InputSanitizationMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        if isinstance(event, Message) and event.text:
            sanitized_text = html.escape(event.text)
            if sanitized_text != event.text:
                logger.info(f"Sanitized input from user {event.from_user.id if event.from_user else 'unknown'}")
            data['sanitized_text'] = sanitized_text
        
        return await handler(event, data)
