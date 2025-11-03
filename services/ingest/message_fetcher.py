from datetime import datetime, timedelta
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class MockMessageFetcher:
    async def fetch_messages(
        self, channel_id: int, limit: int, offset_id: Optional[int] = None
    ) -> List[dict]:
        logger.info(
            f"Fetching messages for channel {channel_id}, "
            f"limit={limit}, offset_id={offset_id}"
        )
        
        messages = []
        start_id = offset_id or 1000
        
        for i in range(limit):
            message_id = start_id + i
            timestamp = datetime.utcnow() - timedelta(hours=i)
            
            messages.append({
                "message_id": message_id,
                "text": f"Test message {message_id} from channel {channel_id}",
                "timestamp": timestamp.isoformat(),
                "channel_id": channel_id,
            })
        
        return messages
