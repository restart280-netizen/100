"""Bot middleware for dependency injection, rate limiting, and error handling."""

import time
import asyncio
from typing import Callable, Dict, Any, Optional, List
from functools import wraps
from contextlib import asynccontextmanager

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession

from .models import get_db, User, UserSession
from .config import get_bot_settings
from shared.logging import get_logger

logger = get_logger(__name__)


class DatabaseMiddleware(BaseMiddleware):
    """Middleware for database session injection."""
    
    async def __call__(
        self,
        handler: Callable,
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Inject database session into handler data."""
        async with get_db() as session:
            data["db_session"] = session
            return await handler(event, data)


class UserMiddleware(BaseMiddleware):
    """Middleware for user authentication and session management."""
    
    async def __call__(
        self,
        handler: Callable,
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Inject user and session into handler data."""
        db_session: AsyncSession = data["db_session"]
        
        # Get user from telegram
        if isinstance(event, Message):
            telegram_user = event.from_user
        elif isinstance(event, CallbackQuery):
            telegram_user = event.from_user
        else:
            return await handler(event, data)
        
        if not telegram_user:
            return await handler(event, data)
        
        # Get or create user
        user = await self._get_or_create_user(db_session, telegram_user)
        data["user"] = user
        
        # Get or create session
        session = await self._get_or_create_session(db_session, user.id, event)
        data["user_session"] = session
        
        return await handler(event, data)
    
    async def _get_or_create_user(self, session: AsyncSession, telegram_user) -> User:
        """Get existing user or create new one."""
        from sqlalchemy import select
        
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_user.id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            # Update user info if needed
            if (user.username != telegram_user.username or
                user.first_name != telegram_user.first_name or
                user.last_name != telegram_user.last_name):
                user.username = telegram_user.username
                user.first_name = telegram_user.first_name
                user.last_name = telegram_user.last_name
                await session.commit()
        else:
            # Create new user
            user = User(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name,
                is_admin=telegram_user.id in bot_settings.admin_ids
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            
            logger.info(
                "New user registered",
                telegram_id=telegram_user.id,
                username=telegram_user.username
            )
        
        return user
    
    async def _get_or_create_session(
        self, 
        session: AsyncSession, 
        user_id: int, 
        event: TelegramObject
    ) -> UserSession:
        """Get existing session or create new one."""
        from sqlalchemy import select
        
        result = await session.execute(
            select(UserSession).where(UserSession.user_id == user_id)
        )
        user_session = result.scalar_one_or_none()
        
        if user_session:
            # Update last activity
            from sqlalchemy.sql import func
            user_session.last_activity = func.now()
            if isinstance(event, Message) and event.text:
                user_session.last_command = event.text.split()[0] if event.text else None
            await session.commit()
        else:
            # Create new session
            user_session = UserSession(user_id=user_id)
            session.add(user_session)
            await session.commit()
            await session.refresh(user_session)
        
        return user_session


class RateLimitMiddleware(BaseMiddleware):
    """Middleware for rate limiting commands."""
    
    def __init__(self):
        self._user_requests: Dict[int, List[float]] = {}
        self._lock = asyncio.Lock()
    
    async def __call__(
        self,
        handler: Callable,
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Check rate limits before processing handler."""
        settings = get_bot_settings()
        if not settings.rate_limit_enabled:
            return await handler(event, data)
        
        # Get user ID
        if isinstance(event, Message):
            user_id = event.from_user.id
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
        else:
            return await handler(event, data)
        
        # Check rate limit
        if await self._is_rate_limited(user_id):
            logger.warning(
                "Rate limit exceeded",
                user_id=user_id
            )
            
            if isinstance(event, Message):
                await event.answer(
                    "⚠️ Too many requests! Please wait a moment before trying again."
                )
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "⚠️ Too many requests! Please wait a moment.",
                    show_alert=True
                )
            return
        
        return await handler(event, data)
    
    async def _is_rate_limited(self, user_id: int) -> bool:
        """Check if user is rate limited."""
        async with self._lock:
            now = time.time()
            minute_ago = now - 60
            
            # Clean old requests
            if user_id in self._user_requests:
                self._user_requests[user_id] = [
                    req_time for req_time in self._user_requests[user_id]
                    if req_time > minute_ago
                ]
            else:
                self._user_requests[user_id] = []
            
            # Check burst limit
            if len(self._user_requests[user_id]) >= settings.rate_limit_burst_size:
                return True
            
            # Add current request
            self._user_requests[user_id].append(now)
            
            # Check minute limit
            return len(self._user_requests[user_id]) > settings.rate_limit_requests_per_minute


class ErrorHandlingMiddleware(BaseMiddleware):
    """Middleware for centralized error handling."""
    
    async def __call__(
        self,
        handler: Callable,
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Handle errors in handlers."""
        try:
            return await handler(event, data)
        except Exception as e:
            logger.error(
                "Unhandled error in bot handler",
                error=str(e),
                error_type=type(e).__name__,
                user_id=data.get("user", {}).telegram_id if data.get("user") else None
            )
            
            # Send error message to user
            if isinstance(event, Message):
                try:
                    await event.answer(
                        "❌ An error occurred while processing your request. "
                        "Please try again later or contact support if the problem persists."
                    )
                except Exception:
                    pass  # Ignore errors in error handling
            elif isinstance(event, CallbackQuery):
                try:
                    await event.answer(
                        "❌ An error occurred. Please try again.",
                        show_alert=True
                    )
                except Exception:
                    pass  # Ignore errors in error handling


@asynccontextmanager
async def redis_lock(redis_client, key: str, timeout: int = 10):
    """Redis lock context manager."""
    import uuid
    
    lock_key = f"lock:{key}"
    lock_value = str(uuid.uuid4())
    
    # Try to acquire lock
    acquired = await redis_client.set(lock_key, lock_value, nx=True, ex=timeout)
    
    if not acquired:
        raise RuntimeError(f"Could not acquire lock for {key}")
    
    try:
        yield lock_value
    finally:
        # Release lock
        await redis_client.eval("""
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
        """, 1, lock_key, lock_value)


def admin_required(func):
    """Decorator to require admin privileges."""
    @wraps(func)
    async def wrapper(message_or_callback, *args, **kwargs):
        # Extract user from data if available
        user = None
        if args and isinstance(args[0], dict) and "user" in args[0]:
            user = args[0]["user"]
        elif hasattr(message_or_callback, "from_user"):
            # Fallback: check if user is admin by telegram ID
            user_id = message_or_callback.from_user.id
            admin_ids = get_bot_settings().admin_ids
        if user_id not in admin_ids:
                if isinstance(message_or_callback, Message):
                    await message_or_callback.answer(
                        "⚠️ This command is only available to administrators."
                    )
                elif isinstance(message_or_callback, CallbackQuery):
                    await message_or_callback.answer(
                        "⚠️ Admin only command.",
                        show_alert=True
                    )
                return
            return await func(message_or_callback, *args, **kwargs)
        
        if user and not user.is_admin:
            if isinstance(message_or_callback, Message):
                await message_or_callback.answer(
                    "⚠️ This command is only available to administrators."
                )
            elif isinstance(message_or_callback, CallbackQuery):
                await message_or_callback.answer(
                    "⚠️ Admin only command.",
                    show_alert=True
                )
            return
        
        return await func(message_or_callback, *args, **kwargs)
    
    return wrapper