import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class VoiceAIAgent(BaseAgent):
    """AGENT 6: VOICE AI (Prosody & Confidence Analysis)."""
    
    agent_name = "VoiceAI"
    output_event = AgentOutputEvent.VOICE_OUTPUT

    async def evaluate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze transcription for prosody signals (pace, fillers)."""
        transcript = data.get("answer", "")
        duration = data.get("metadata", {}).get("duration", 10.0)
        
        words = transcript.split()
        word_count = len(words)
        pace_wpm = round((word_count / max(duration, 1)) * 60, 0)
        
        filler_words = ["um", "uh", "like", "actually", "basically"]
        filler_count = sum(1 for w in words if w.lower() in filler_words)
        filler_ratio = filler_count / max(word_count, 1)
        
        confidence = max(0, min(100, 85 - (filler_ratio * 200) - abs(pace_wpm - 140) * 0.2))
        
        return {
            "confidence_score": round(confidence, 1),
            "pace_wpm": pace_wpm,
            "filler_ratio": round(filler_ratio, 3),
            "assessment": "Optimal" if 120 <= pace_wpm <= 160 else "Nervous" if pace_wpm > 180 else "Hesitant"
        }
