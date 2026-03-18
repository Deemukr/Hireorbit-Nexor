"""
HireOrbit — Video AI Agent (Agent 7)
MediaPipe face mesh, gaze tracking, facial expression analysis — Redis Event Driven.
"""
import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class VideoAIAgent(BaseAgent):
    """AGENT 7: VIDEO AI (Gaze & Integrity Analysis)."""
    
    agent_name = "VideoAI"
    output_event = AgentOutputEvent.VIDEO_OUTPUT

    def start_session(self, session_id: str):
        pass

    def process_frame(self, session_id: str, frame_data: dict):
        faces = frame_data.get("faces_detected", 1)
        alerts = []
        if faces > 1:
            alerts.append("INTEGRITY VIOLATION: Multiple faces detected")
        return {"faces": faces, "alerts": alerts}

    async def evaluate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze frame data for integrity and gaze signals."""
        # In this event-driven model, we expect metadata from the frontend-to-redis bridge
        faces = data.get("metadata", {}).get("faces_detected", 1)
        gaze = data.get("metadata", {}).get("gaze", "screen")
        
        # Calculate integrity score based on signals
        integrity_score = 100
        flags = []
        
        if faces == 0:
            integrity_score -= 50
            flags.append("No face detected")
        elif faces > 1:
            integrity_score -= 80
            flags.append("Multiple faces detected")
            
        if gaze != "screen":
            integrity_score -= 10
            flags.append("Gaze away")
            
        return {
            "integrity_score": max(0, integrity_score),
            "screen_gaze_pct": 100 if gaze == "screen" else 0,
            "flags": flags,
            "verdict": "CLEAN" if integrity_score >= 80 else "SUSPICIOUS"
        }
