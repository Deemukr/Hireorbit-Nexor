from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import logging
from infra.redis_manager import RedisManager
from infra.events import InterviewEvent, AgentOutputEvent

router = APIRouter()
redis = RedisManager()
logger = logging.getLogger(__name__)

class VideoFrame(BaseModel):
    session_id: str
    metadata: Dict[str, Any] = {}

class AntiCheatEvent(BaseModel):
    session_id: str
    event_type: str

@router.post("/session/frame")
async def submit_frame(req: VideoFrame):
    """Publish video frame metadata to Redis."""
    try:
        redis.publish(AgentOutputEvent.VIDEO_OUTPUT, {
            "session_id": req.session_id,
            "metadata": req.metadata
        })
        return {"success": True, "status": "processed"}
    except Exception as e:
        logger.error(f"Video Frame Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anti-cheat/event")
async def record_anti_cheat_event(req: AntiCheatEvent):
    """Publish anti-cheat event to Redis."""
    try:
        redis.publish(InterviewEvent.INTEGRITY_EVENT, {
            "session_id": req.session_id,
            "event_type": req.event_type
        })
        return {"success": True, "status": "recorded"}
    except Exception as e:
        logger.error(f"Anti-Cheat Event Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
