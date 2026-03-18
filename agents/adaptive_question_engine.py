"""
HireOrbit — Adaptive Question Engine (Agent 3)
Generates dynamic questions based on role, difficulty, and previous answers.
"""
import random
from typing import Dict, List, Optional
import json, os

class AdaptiveQuestionEngine:
    """Generates interview questions that adapt to candidate performance."""

    DIFFICULTY_LEVELS = ["beginner", "intermediate", "senior", "expert"]
    DEFAULT_DIFFICULTY = "intermediate"

    QUESTION_BANK = {
        "python": {
            "beginner": ["What is a list comprehension in Python?", "Explain the difference between list and tuple.", "What is a decorator?"],
            "intermediate": ["Explain Python's GIL and its implications.", "How does memory management work in Python?", "What are metaclasses?"],
            "senior": ["Design a distributed task queue using Python asyncio.", "Explain CPython's memory allocator.", "How would you optimize a slow pandas pipeline?"],
            "expert": ["Implement a custom memory-efficient iterator for 10TB dataset.", "Design a Python JIT compiler extension.", "Explain GC internals and tuning."],
        },
        "system_design": {
            "beginner": ["What is a REST API?", "Explain client-server architecture.", "What is a database index?"],
            "intermediate": ["Design a URL shortener.", "How would you design a cache layer?", "Explain CAP theorem."],
            "senior": ["Design Twitter's trending topics system.", "How would you build a distributed rate limiter?", "Design a real-time leaderboard."],
            "expert": ["Design a globally distributed database with eventual consistency.", "Architect a multi-tenant SaaS platform for 10M users.", "Design Netflix's recommendation engine."],
        },
        "behavioral": {
            "beginner": ["Tell me about yourself.", "What are your strengths?", "Why do you want this job?"],
            "intermediate": ["Describe a challenging project you led.", "How do you handle tight deadlines?", "Tell me about a conflict with a teammate."],
            "senior": ["Describe how you drove a major technical decision.", "How have you mentored junior engineers?", "Tell me about a failed project and what you learned."],
            "expert": ["How have you influenced engineering culture at scale?", "Describe building a team from scratch.", "How do you make build-vs-buy decisions?"],
        },
    }

    def __init__(self):
        self.session_state: Dict[str, Dict] = {}

    def start_session(self, session_id: str, role: str, domain: str = "python", round_type: str = "L1") -> Dict:
        difficulty = {"L1": "beginner", "L2": "intermediate", "L3": "senior"}.get(round_type, "intermediate")
        self.session_state[session_id] = {
            "role": role, "domain": domain, "round": round_type,
            "difficulty": difficulty, "question_count": 0,
            "correct_streak": 0, "wrong_streak": 0,
            "asked_questions": [], "scores": [],
        }
        return {"session_id": session_id, "starting_difficulty": difficulty}

    def get_next_question(self, session_id: str) -> Dict:
        state = self.session_state.get(session_id)
        if not state:
            return {"error": "Session not found"}
        domain = state["domain"] if state["domain"] in self.QUESTION_BANK else "system_design"
        difficulty = state["difficulty"]
        pool = self.QUESTION_BANK[domain][difficulty]
        asked = state["asked_questions"]
        available = [q for q in pool if q not in asked]
        if not available:
            # Try adjacent difficulty
            idx = self.DIFFICULTY_LEVELS.index(difficulty)
            alt = self.DIFFICULTY_LEVELS[max(0, idx-1)]
            available = self.QUESTION_BANK[domain].get(alt, pool)
        question = random.choice(available) if available else pool[0]
        state["asked_questions"].append(question)
        state["question_count"] += 1
        return {
            "question_number": state["question_count"],
            "question": question,
            "difficulty": difficulty,
            "domain": domain,
            "round": state["round"],
        }

    def record_answer_score(self, session_id: str, score: float) -> Dict:
        """Adapts difficulty based on score. Score 0-10."""
        state = self.session_state.get(session_id)
        if not state:
            return {"error": "Session not found"}
        state["scores"].append(score)
        current_idx = self.DIFFICULTY_LEVELS.index(state["difficulty"])
        if score >= 8:
            state["correct_streak"] += 1
            state["wrong_streak"] = 0
            if state["correct_streak"] >= 2 and current_idx < 3:
                state["difficulty"] = self.DIFFICULTY_LEVELS[current_idx + 1]
                state["correct_streak"] = 0
        elif score <= 4:
            state["wrong_streak"] += 1
            state["correct_streak"] = 0
            if state["wrong_streak"] >= 2 and current_idx > 0:
                state["difficulty"] = self.DIFFICULTY_LEVELS[current_idx - 1]
                state["wrong_streak"] = 0
        avg = sum(state["scores"]) / len(state["scores"])
        return {"new_difficulty": state["difficulty"], "average_score": round(avg, 1), "questions_asked": state["question_count"]}

    def health_check(self) -> Dict:
        return {"agent": "AdaptiveQuestionEngine", "status": "healthy", "domains": list(self.QUESTION_BANK.keys()), "active_sessions": len(self.session_state)}
