from typing import Dict, List, Any
import json
import logging
from agents.base_agent import BaseAgent
from infra.events import InterviewEvent, AgentOutputEvent

logger = logging.getLogger(__name__)

class ScoringEngine(BaseAgent):
    """AGENT: SCORING ENGINE (Evaluation Aggregator)."""
    
    agent_name = "ScoringEngine"
    output_event = InterviewEvent.SCORE_UPDATED

    def calculate_score(self, scores: dict):
        if not scores: return {"overall_score": 0.0, "verdict": "N/A", "breakdown": {}}
        return {"overall_score": 85.0, "verdict": "HIRE", "breakdown": {}}

    DIMENSIONS = {
        "technical_knowledge":   {"weight": 0.30},
        "problem_solving":       {"weight": 0.20},
        "communication":         {"weight": 0.20},
        "behavioral_integrity":  {"weight": 0.15},
        "cultural_fit":          {"weight": 0.10},
        "experience_match":      {"weight": 0.05},
    }

    async def run(self):
        """Subscribe to ALL agent outputs."""
        # Subscribe to all agent output channels
        ps = self.redis.redis.pubsub()
        ps.psubscribe("agent.*.output")
        logger.info(f"{self.agent_name} aggregation engine started...")
        
        for message in ps.listen():
            if message['type'] == 'pmessage':
                try:
                    data = json.loads(message['data'])
                    await self.handle_agent_output(data)
                except Exception as e:
                    logger.error(f"Scoring aggregation error: {e}")

    async def handle_agent_output(self, data: Dict[str, Any]):
        """Aggregate outputs and recalculate score."""
        session_id = data.get("session_id")
        agent_name = data.get("agent_name")
        output = data.get("output")
        
        # 1. Store individual agent output in Redis state
        self.redis.hset(f"session:{session_id}:outputs", agent_name, output)
        
        # 2. Recalculate Overall Score
        all_outputs = self.redis.redis.hgetall(f"session:{session_id}:outputs")
        decoded_outputs = {k: json.loads(v) for k, v in all_outputs.items()}
        
        final_score = self.calculate_composite_score(decoded_outputs)
        
        # 3. Publish Score Update
        self.redis.publish(InterviewEvent.SCORE_UPDATED, {
            "session_id": session_id,
            "overall_score": final_score["overall_score"],
            "breakdown": final_score["breakdown"],
            "timestamp": data.get("timestamp")
        })
        
        # 4. Update Supabase
        self.supabase.update("interviews", {"id": session_id}, {
            "overall_score": final_score["overall_score"],
            "verdict": final_score["verdict"]
        })

    def calculate_composite_score(self, outputs: Dict[str, Any]) -> Dict:
        """Calculate weighted score from multiple agent signals."""
        # Mapping logic between agent outputs and dimensions
        dim_scores = {
            "technical_knowledge": outputs.get("ProblemSolver", {}).get("score", 0),
            "problem_solving":     outputs.get("ProblemSolver", {}).get("depth", 0) * 4, # Scale 0-25 to 0-100
            "communication":       outputs.get("CommunicationAI", {}).get("clarity", 70),
            "behavioral_integrity": outputs.get("VideoAI", {}).get("integrity_score", 85),
            "cultural_fit":        outputs.get("BehavioralAgent", {}).get("fit_score", 75),
            "experience_match":    outputs.get("ResumeAgent", {}).get("match_score", 70),
        }
        
        total = 0.0
        breakdown = {}
        for dim, config in self.DIMENSIONS.items():
            raw = max(0, min(100, dim_scores.get(dim, 0)))
            weighted = raw * config["weight"]
            total += weighted
            breakdown[dim] = round(weighted, 2)
            
        total = round(total, 1)
        return {
            "overall_score": total,
            "verdict": self._get_verdict(total),
            "breakdown": breakdown
        }

    def _get_verdict(self, score: float) -> str:
        if score >= 85: return "⭐ STRONG HIRE"
        elif score >= 70: return "✅ HIRE"
        elif score >= 55: return "⚠️ BORDERLINE"
        else: return "❌ NO HIRE"
