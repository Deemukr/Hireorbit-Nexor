"""
HireOrbit — Orchestrator Core (Agent 1)
Central brain that routes all 10 specialized agents using Redis events.
"""
import json
import logging
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime

from infra.redis_manager import RedisManager
from infra.supabase_client import SupabaseManager
from infra.events import InterviewEvent

logger = logging.getLogger(__name__)

class OrchestratorAgent:
    """Central orchestrator — routes all 10 HireOrbit agents via Redis Events."""

    def __init__(self):
        self.redis = RedisManager()
        self.supabase = SupabaseManager()
        self.active_subscriptions = {}

    async def start_interview(self, session_id: str, candidate_data: Dict) -> Dict:
        """Initialize session in Redis and Supabase, then publish start event."""
        session_state = {
            "session_id": session_id,
            "candidate": candidate_data,
            "started_at": datetime.utcnow().isoformat(),
            "stage": "intake",
            "round": candidate_data.get("round", "L1"),
            "status": "active",
            "answers": []
        }
        
        # 1. Store in Redis (short-term)
        self.redis.hset(f"session:{session_id}", "state", session_state)
        
        # 2. Store in Supabase (long-term)
        self.supabase.insert("interviews", {
            "id": session_id,
            "candidate_name": candidate_data.get("name"),
            "role": candidate_data.get("role"),
            "status": "started"
        })
        
        # 3. Publish Event
        self.redis.publish(InterviewEvent.INTERVIEW_STARTED, session_state)
        
        logger.info(f"Interview Cluster Started: {session_id}")
        return {"session_id": session_id, "status": "started"}

    async def process_candidate_response(self, session_id: str, answer: str, metadata: Dict = None) -> Dict:
        """Handle new candidate answer and trigger parallel agent evaluation."""
        state = self.redis.hget(f"session:{session_id}", "state")
        if not state: return {"error": "Session Not Found"}
        
        event_data = {
            "session_id": session_id,
            "answer": answer,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {},
            "round": state.get("round", "L1")
        }
        
        # 1. Update Redis State
        state["answers"].append(event_data)
        self.redis.hset(f"session:{session_id}", "state", state)
        
        # 2. Log to Supabase Events
        self.supabase.insert("interview_events", {
            "interview_id": session_id,
            "event_type": InterviewEvent.CANDIDATE_RESPONSE,
            "payload": event_data
        })
        
        # 3. Trigger ALL Agents via Redis PubSub
        self.redis.publish(InterviewEvent.CANDIDATE_RESPONSE, event_data)
        
        return {"status": "broadcasted", "agents_triggered": ["all"]}

    async def aggregate_agent_outputs(self, session_id: str):
        """Background listener for agent outputs to update the scoring engine."""
        # This will be implemented in a separate background consumer/worker
        pass

    def get_session_state(self, session_id: str) -> Optional[Dict]:
        return self.redis.hget(f"session:{session_id}", "state")

    def health_check(self) -> Dict:
        return {
            "agent": "OrchestratorAgent",
            "status": "healthy",
            "redis": self.redis.ping() if hasattr(self.redis, 'ping') else "connected",
            "supabase": "connected" if self.supabase.client else "disconnected"
        }
