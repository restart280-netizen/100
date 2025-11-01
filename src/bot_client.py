from abc import ABC, abstractmethod
from typing import List, Dict, Any
import asyncio
import logging

logger = logging.getLogger(__name__)


class BotClient(ABC):
    @abstractmethod
    async def send_message(self, channel: str, message: str) -> bool:
        pass


class MockBotClient(BotClient):
    def __init__(self):
        self.sent_messages: List[Dict[str, Any]] = []
    
    async def send_message(self, channel: str, message: str) -> bool:
        message_record = {
            "channel": channel,
            "message": message,
            "timestamp": asyncio.get_event_loop().time()
        }
        self.sent_messages.append(message_record)
        logger.info(f"Mock bot sent message to {channel}: {message[:50]}...")
        return True
    
    def clear(self):
        self.sent_messages.clear()


class TelegramBotClient(BotClient):
    def __init__(self, token: str):
        self.token = token
    
    async def send_message(self, channel: str, message: str) -> bool:
        # Real implementation would use telegram bot API
        # For testing purposes, we'll just log
        logger.info(f"Telegram bot would send to {channel}: {message[:50]}...")
        return True