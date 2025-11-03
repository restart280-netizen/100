from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services import bot_service
from app.observability import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/bot", tags=["bot"])


class BotInteractionRequest(BaseModel):
    interaction_type: str
    user_id: str
    message: str


@router.post("/interact")
async def bot_interaction(request: BotInteractionRequest):
    try:
        logger.info(
            "Received bot interaction",
            extra={
                "interaction_type": request.interaction_type,
                "user_id": request.user_id
            }
        )
        
        result = await bot_service.handle_interaction(
            interaction_type=request.interaction_type,
            user_id=request.user_id,
            message=request.message
        )
        
        return result
    
    except Exception as e:
        logger.error(
            "Bot interaction failed",
            extra={
                "interaction_type": request.interaction_type,
                "user_id": request.user_id,
                "error": str(e)
            }
        )
        raise HTTPException(status_code=500, detail=str(e))
