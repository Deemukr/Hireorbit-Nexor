"""
HireOrbit — Multi-Round Pipeline Agent (Agent 11) ← NEW
Orchestrates L1 → L2 → L3 flow with bypass logic.
"""
from typing import Dict, Optional
from datetime import datetime, timedelta

class MultiRoundPipelineAgent:
    """
    Manages multi-round interview workflow:
    L1 (Technical Screen) → L2 (Deep Technical) → L3 (Manager/Panel)
    Bypass L3 if L2 score >= 90.
    """

    ROUND_CONFIG = {
        "L1": {"duration_min": 30, "questions": 5, "pass_threshold": 60, "focus": "Technical basics + communication"},
        "L2": {"duration_min": 60, "questions": 8, "pass_threshold": 70, "bypass_l3_if": 90, "focus": "Deep technical + system design"},
        "L3": {"duration_min": 45, "questions": 6, "pass_threshold": 70, "focus": "Leadership + cultural fit + panel"},
    }

    def __init__(self):
        self.pipelines: Dict[str, Dict] = {}

    def create_pipeline(self, candidate_id: str, job_id: str, role: str) -> Dict:
        self.pipelines[candidate_id] = {
            "candidate_id": candidate_id, "job_id": job_id, "role": role,
            "current_round": "L1", "rounds_completed": [],
            "round_scores": {}, "status": "active",
            "created_at": datetime.utcnow().isoformat(),
            "bypass_l3": False, "final_decision": None,
        }
        return {"pipeline_created": True, "candidate_id": candidate_id, "starting_round": "L1"}

    def complete_round(self, candidate_id: str, round_score: float, moderator_notes: str = "") -> Dict:
        pipeline = self.pipelines.get(candidate_id)
        if not pipeline:
            return {"error": "Pipeline not found"}
        current = pipeline["current_round"]
        config = self.ROUND_CONFIG[current]
        pipeline["rounds_completed"].append(current)
        pipeline["round_scores"][current] = round_score
        passed = round_score >= config["pass_threshold"]
        bypass_l3 = False
        next_round = None

        if not passed:
            pipeline["status"] = "rejected"
            pipeline["final_decision"] = f"Rejected at {current} — score {round_score} below threshold {config['pass_threshold']}"
            return {"outcome": "REJECTED", "round": current, "score": round_score, "pipeline_status": "rejected"}

        if current == "L1":
            next_round = "L2"
        elif current == "L2":
            if round_score >= config.get("bypass_l3_if", 100):
                bypass_l3 = True
                pipeline["bypass_l3"] = True
                pipeline["status"] = "completed"
                pipeline["final_decision"] = f"HIRE — L3 bypassed (L2 score: {round_score})"
                return {"outcome": "BYPASS_L3", "round": current, "score": round_score, "message": "L3 bypassed — exceptional L2 score", "final_decision": pipeline["final_decision"]}
            else:
                next_round = "L3"
        elif current == "L3":
            pipeline["status"] = "completed"
            pipeline["final_decision"] = f"HIRE — All rounds passed"
            return {"outcome": "HIRE", "round": current, "score": round_score, "final_decision": pipeline["final_decision"]}

        pipeline["current_round"] = next_round
        scheduled = (datetime.utcnow() + timedelta(days=2)).isoformat()
        return {
            "outcome": "ADVANCE",
            "completed_round": current,
            "score": round_score,
            "next_round": next_round,
            "next_round_config": self.ROUND_CONFIG.get(next_round, {}),
            "scheduled_at": scheduled,
        }

    def get_pipeline_status(self, candidate_id: str) -> Dict:
        return self.pipelines.get(candidate_id, {"error": "Not found"})

    def add_moderator(self, candidate_id: str, moderator_email: str) -> Dict:
        pipeline = self.pipelines.get(candidate_id, {})
        pipeline["moderator"] = moderator_email
        return {"moderator_assigned": moderator_email, "round": pipeline.get("current_round")}

    def health_check(self) -> Dict:
        return {"agent": "MultiRoundPipelineAgent", "status": "healthy", "active_pipelines": len([p for p in self.pipelines.values() if p.get("status") == "active"]), "round_config": self.ROUND_CONFIG}
