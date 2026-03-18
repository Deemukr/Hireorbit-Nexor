from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import List, Dict, Any
import json
import logging
import asyncio
from infra.redis_manager import RedisManager
from infra.events import InterviewEvent, AgentOutputEvent

router = APIRouter()
redis = RedisManager()
logger = logging.getLogger(__name__)

class EvalRequest(BaseModel):
    session_id: str
    round: int
    qi: int
    question: str
    answer: str
    metadata: Dict[str, Any] = {}

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[session_id] = websocket

    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]

    async def send_personal_message(self, message: str, session_id: str):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(message)

ws_manager = WebSocketManager()

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await ws_manager.connect(session_id, websocket)
    try:
        # Subscribe to agent outputs for this session
        pubsub = redis.redis.pubsub()
        pubsub.psubscribe(f"agent.*.output")
        pubsub.subscribe(InterviewEvent.SCORE_UPDATED)
        
        while True:
            # Check for Redis messages and push to WS
            message = pubsub.get_message(ignore_subscribe_messages=True)
            if message and (message['type'] == 'message' or message['type'] == 'pmessage'):
                try:
                    data = json.loads(message['data'])
                    if data.get("session_id") == session_id:
                        await websocket.send_json(data)
                except Exception as e:
                    logger.error(f"Failed to send WS message: {e}")
            
            await asyncio.sleep(0.01) # Low latency
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session: {session_id}")
    except Exception as e:
        logger.error(f"WS Error: {e}")
    finally:
        ws_manager.disconnect(session_id)

@router.post("/evaluate")
async def evaluate_answer(req: EvalRequest):
    """Publish candidate response to Redis for parallel processing."""
    try:
        # 1. Log event to Redis
        event_data = {
            "session_id": req.session_id,
            "round": req.round,
            "qi": req.qi,
            "question": req.question,
            "answer": req.answer,
            "metadata": req.metadata,
            "timestamp": None # Will be set by publisher
        }
        
        # 2. Publish to Redis
        redis.publish(InterviewEvent.CANDIDATE_RESPONSE, event_data)
        
        return {"success": True, "status": "processing", "session_id": req.session_id}

    except Exception as e:
        logger.error(f"Evaluation Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/questions/{round_num}")
async def get_questions(round_num: int):
    """Refined question retrieval logic."""
    if round_num == 1:
        return {"round": 1, "questions": [
            "Please introduce yourself and summarize your career journey.",
            "What is your current notice period and availability?",
            "Tell me about a project you are proud of."
        ]}
    elif round_num == 2:
        return {"round": 2, "questions": [
            "Explain the CAP theorem and its practical applications.",
            "How do you approach scaling a distributed system?",
            "Describe a complex technical problem you solved recently."
        ]}
    else:
        return {"round": 3, "questions": [
            "How do you handle team members missing deliverables?",
            "Describe your process for managing changing requirements.",
            "What does ownership mean to you in a leadership role?"
        ]}
