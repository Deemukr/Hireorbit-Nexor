import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class DecisionAgent(BaseAgent):
    """AGENT 10: DECISION AGENT (Final Hiring Verdict)."""
    
    agent_name = "DecisionAgent"
    output_event = AgentOutputEvent.DECISION_OUTPUT

    def decide(self, score_data: dict, integrity_score: int = 100):
        if integrity_score < 60:
            return {"final_decision": "DISQUALIFIED", "confidence": 1.0}
        return {"final_decision": "HIRE", "confidence": 0.95}

    async def run(self):
        """Listen for Score Updates to make a final decision."""
        ps = self.redis.redis.pubsub()
        ps.subscribe(InterviewEvent.SCORE_UPDATED)
        logger.info(f"{self.agent_name} started and listening for score updates...")
        
        for message in ps.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    await self.handle_score_update(data)
                except Exception as e:
                    logger.error(f"Decision logic error: {e}")

    async def handle_score_update(self, data: Dict[str, Any]):
        """Evaluate score and make a decision."""
        session_id = data.get("session_id")
        score = data.get("overall_score", 0)
        
        # 1. Decision Logic
        verdict = "REJECT"
        recommendation = "Do not proceed"
        
        if score >= 85:
            verdict = "STRONG HIRE"
            recommendation = "Fast-track to offer stage"
        elif score >= 70:
            verdict = "HIRE"
            recommendation = "Proceed to next level"
        elif score >= 55:
            verdict = "BORDERLINE"
            recommendation = "Schedule manager review"

        decision = {
            "verdict": verdict,
            "score": score,
            "recommendation": recommendation,
            "timestamp": data.get("timestamp")
        }
        
        # 2. Store and Publish
        self.redis.hset(f"session:{session_id}:outputs", self.agent_name, decision)
        self.redis.publish(self.output_event, {
            "session_id": session_id,
            "agent_name": self.agent_name,
            "output": decision
        })
        
        # 3. Finalize in Supabase
        self.supabase.update("interviews", {"id": session_id}, {
            "status": "completed",
            "verdict": verdict
        })
        
        logger.info(f"Final Decision for {session_id}: {verdict}")
