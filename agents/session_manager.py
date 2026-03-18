import json
import logging
import os
from typing import Optional, Dict, Any
from infra.redis_manager import RedisManager
from infra.supabase_client import SupabaseManager

logger = logging.getLogger(__name__)
redis = RedisManager()
supabase = SupabaseManager()

def create_session(config: Dict[str, Any]) -> Dict[str, Any]:
    """Create session in Redis and Supabase."""
    session_id = config.get("session_id") or f"NH-{os.urandom(3).hex().upper()}"
    config["session_id"] = session_id
    
    # 1. Initialize Redis State
    redis.hset(f"session:{session_id}:state", "status", "active")
    redis.hset(f"session:{session_id}:state", "config", config)
    
    # 2. Initialize Supabase
    supabase.insert("interviews", {
        "id": session_id,
        "candidate_id": config.get("candidate_id"),
        "status": "active",
        "metadata": config
    })
    
    return {"session_id": session_id, "status": "active"}

def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve session state from Redis."""
    state = redis.redis.hgetall(f"session:{session_id}:state")
    if not state:
        return None
    return {k: json.loads(v) if k == "config" else v for k, v in state.items()}

def update_session(session_id: str, updates: Dict[str, Any]):
    """Update session in both stores."""
    for k, v in updates.items():
        redis.hset(f"session:{session_id}:state", k, v)
    
    supabase.update("interviews", {"id": session_id}, updates)

def record_answer(session_id: str, round: int, qi: int, answer: str):
    """Bridge for tests."""
    redis.hset(f"session:{session_id}:answers", f"r{round}:q{qi}", answer)

def complete_round(session_id: str, round: int, score: float):
    """Bridge for tests."""
    redis.hset(f"session:{session_id}:state", f"r{round}_score", score)
    redis.hset(f"session:{session_id}:state", f"r{round}_passed", score >= 60)
