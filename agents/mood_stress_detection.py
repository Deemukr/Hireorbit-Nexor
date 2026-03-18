import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class MoodStressDetectionAgent(BaseAgent):
    """AGENT 5: MOOD INTELLIGENCE (Real-time Emotional State)."""
    
    agent_name = "MoodIntelligence"
    output_event = AgentOutputEvent.MOOD_OUTPUT

    def detect(self, audio_signals: dict, video_signals: dict):
        return {"stress_level": "LOW", "mood": "Neutral"}

    async def run(self):
        """Listen for Voice and Video outputs to detect mood changes."""
        ps = self.redis.redis.pubsub()
        ps.subscribe(AgentOutputEvent.VOICE_OUTPUT, AgentOutputEvent.VIDEO_OUTPUT)
        logger.info(f"{self.agent_name} started and listening for emotional signals...")
        
        for message in ps.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    await self.handle_emotional_signal(data)
                except Exception as e:
                    logger.error(f"Mood aggregation error: {e}")

    async def handle_emotional_signal(self, data: Dict[str, Any]):
        """Detect mood/stress from voice/video signals."""
        session_id = data.get("session_id")
        
        # 1. Get current outputs from Redis
        all_outputs = self.redis.redis.hgetall(f"session:{session_id}:outputs")
        decoded = {k: json.loads(v) for k, v in all_outputs.items()}
        
        # 2. Analyze Mood
        mood_data = self.analyze_mood(decoded)
        
        # 3. Store and Publish
        self.redis.hset(f"session:{session_id}:outputs", self.agent_name, mood_data)
        self.redis.publish(self.output_event, {
            "session_id": session_id,
            "agent_name": self.agent_name,
            "output": mood_data
        })

    def analyze_mood(self, outputs: Dict[str, Any]) -> Dict:
        voice = outputs.get("VoiceAI", {})
        video = outputs.get("VideoAI", {})
        
        pace = voice.get("pace_wpm", 130)
        filler_ratio = voice.get("filler_ratio", 0)
        flags = video.get("flags", [])
        
        stress_score = 0
        if pace > 180 or pace < 80: stress_score += 30
        if filler_ratio > 0.1: stress_score += 20
        if flags: stress_score += len(flags) * 15
        
        mood = "Confident" if stress_score < 20 else "Nervous" if stress_score < 50 else "Stressed"
        
        return {
            "mood": mood,
            "stress_score": min(stress_score, 100),
            "summary": f"Detected {mood} state | Stress Score: {stress_score}"
        }
