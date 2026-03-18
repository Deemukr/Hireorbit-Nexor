import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class BehavioralIntelligenceAgent(BaseAgent):
    """AGENT: BEHAVIORAL AGENT (Multimodal Signal Aggregator)."""
    
    agent_name = "BehavioralAgent"
    output_event = AgentOutputEvent.BEHAVIORAL_OUTPUT

    async def run(self):
        """Listen for Voice and Video outputs to combine them."""
        ps = self.redis.redis.pubsub()
        ps.subscribe(AgentOutputEvent.VOICE_OUTPUT, AgentOutputEvent.VIDEO_OUTPUT)
        logger.info(f"{self.agent_name} started and listening for multimodal signals...")
        
        for message in ps.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    await self.handle_multimodal_signal(data)
                except Exception as e:
                    logger.error(f"Behavioral aggregation error: {e}")

    async def handle_multimodal_signal(self, data: Dict[str, Any]):
        """Aggregate voice/video signals into a behavioral profile."""
        session_id = data.get("session_id")
        
        # 1. Get current outputs from Redis
        all_outputs = self.redis.redis.hgetall(f"session:{session_id}:outputs")
        decoded = {k: json.loads(v) for k, v in all_outputs.items()}
        
        # 2. Analyze Combined Profile
        profile = self.analyze_combined(decoded)
        
        # 3. Store and Publish
        self.redis.hset(f"session:{session_id}:outputs", self.agent_name, profile)
        self.redis.publish(self.output_event, {
            "session_id": session_id,
            "agent_name": self.agent_name,
            "output": profile
        })
        
        logger.info(f"Behavioral Profile Updated for {session_id}: {profile['verdict']}")

    def analyze_combined(self, outputs: Dict[str, Any]) -> Dict:
        voice = outputs.get("VoiceAI", {})
        video = outputs.get("VideoAI", {})
        
        voice_conf = voice.get("confidence_score", 70)
        gaze = video.get("screen_gaze_pct", 80)
        integrity = video.get("integrity_score", 90)
        
        combined = (voice_conf * 0.4 + gaze * 0.4 + integrity * 0.2)
        verdict = "HIGH CONFIDENCE" if combined >= 80 else "MODERATE" if combined >= 60 else "LOW CONFIDENCE"
        
        return {
            "fit_score": round(combined, 1),
            "verdict": verdict,
            "signals": {
                "voice": voice_conf,
                "video_gaze": gaze,
                "video_integrity": integrity
            }
        }
