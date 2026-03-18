import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class AntiCheatIntegrityAgent(BaseAgent):
    """AGENT: INTEGRITY AGENT (Security & Compliance Monitoring)."""
    
    agent_name = "IntegrityAgent"
    output_event = AgentOutputEvent.INTEGRITY_OUTPUT

    def start_session(self, session_id: str):
        self.redis.hset(f"session:{session_id}:integrity", "violations", 0)

    def record_event(self, session_id: str, event_type: str):
        # Count violations in Redis for tests
        current = int(self.redis.hget(f"session:{session_id}:integrity", "violations") or 0)
        new_count = current + 1
        self.redis.hset(f"session:{session_id}:integrity", "violations", new_count)
        
        return {"event_recorded": event_type, "penalty_added": 30}

    def get_integrity_report(self, session_id: str):
        violations = int(self.redis.hget(f"session:{session_id}:integrity", "violations") or 0)
        status = "terminated" if violations >= 3 else "active"
        return {"session_status": status, "violations": violations}

    RULES = {
        "tab_switch": 20,
        "multiple_faces": 80,
        "no_face": 30,
        "gaze_away": 15
    }

    async def evaluate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process security events and update integrity score."""
        event_type = data.get("event_type")
        session_id = data.get("session_id")
        
        # 1. Get current penalty from Redis
        current_penalty = int(self.redis.redis.hget(f"session:{session_id}:state", "penalty") or 0)
        
        # 2. Add penalty
        penalty = self.RULES.get(event_type, 5)
        new_penalty = current_penalty + penalty
        self.redis.redis.hset(f"session:{session_id}:state", "penalty", new_penalty)
        
        integrity_score = max(0, 100 - new_penalty)
        
        return {
            "integrity_score": integrity_score,
            "last_event": event_type,
            "verdict": "CLEAN" if integrity_score >= 80 else "SUSPICIOUS" if integrity_score >= 60 else "VIOLATION"
        }
