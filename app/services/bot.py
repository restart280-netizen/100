import time
import asyncio
from typing import Dict, Any
from app.observability import get_logger, get_tracer, metrics_collector

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class BotService:
    async def handle_interaction(
        self,
        interaction_type: str,
        user_id: str,
        message: str
    ) -> Dict[str, Any]:
        with tracer.start_as_current_span("bot.handle_interaction") as span:
            span.set_attribute("interaction_type", interaction_type)
            span.set_attribute("user_id", user_id)
            span.set_attribute("message_length", len(message))
            
            start_time = time.time()
            
            try:
                logger.info(
                    "Processing bot interaction",
                    extra={
                        "interaction_type": interaction_type,
                        "user_id": user_id,
                        "message_preview": message[:50]
                    }
                )
                
                await asyncio.sleep(0.05)
                
                response = {
                    "user_id": user_id,
                    "interaction_type": interaction_type,
                    "response": f"Processed: {message}",
                    "timestamp": time.time()
                }
                
                duration = time.time() - start_time
                metrics_collector.record_bot_interaction(interaction_type, "success", duration)
                
                logger.info(
                    "Bot interaction completed",
                    extra={
                        "interaction_type": interaction_type,
                        "user_id": user_id,
                        "duration": duration
                    }
                )
                
                span.set_attribute("status", "success")
                
                return response
            
            except Exception as e:
                duration = time.time() - start_time
                metrics_collector.record_bot_interaction(interaction_type, "error", duration)
                
                logger.error(
                    "Bot interaction failed",
                    extra={
                        "interaction_type": interaction_type,
                        "user_id": user_id,
                        "error": str(e)
                    }
                )
                
                span.set_attribute("status", "error")
                span.set_attribute("error", str(e))
                
                raise


bot_service = BotService()
