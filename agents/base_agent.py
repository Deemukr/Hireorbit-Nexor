import json
import logging
import asyncio
from typing import Dict, Any, Optional
from infra.redis_manager import RedisManager
from infra.supabase_client import SupabaseManager
from infra.events import InterviewEvent, AgentOutputEvent

logger = logging.getLogger(__name__)

class BaseAgent:
    """Base class for all 10 specialized agents in HireOrbit."""
    
    agent_name = "BaseAgent"
    output_event = AgentOutputEvent.KNOWLEDGE_OUTPUT

    def __init__(self):
        self.redis = RedisManager()
        self.supabase = SupabaseManager()

    async def run(self):
        """Main loop: Subscribe to candidate responses and process them."""
        pubsub = self.redis.redis.pubsub()
        pubsub.subscribe(InterviewEvent.CANDIDATE_RESPONSE)
        logger.info(f"{self.agent_name} started and listening for {InterviewEvent.CANDIDATE_RESPONSE}...")
        
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True)
            if message and message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    await self.handle_event(data)
                except Exception as e:
                    logger.error(f"{self.agent_name} event handling error: {e}")
            await asyncio.sleep(0.1)

    async def handle_event(self, data: Dict[str, Any]):
        """Override in subclasses to perform specific analysis."""
        session_id = data.get("session_id")
        answer = data.get("answer")
        
        logger.info(f"{self.agent_name} processing response for session: {session_id}")
        
        # 1. Perform Evaluation
        result = await self.evaluate(data)
        
        # 2. Store in Redis
        self.redis.hset(f"session:{session_id}:outputs", self.agent_name, result)
        
        # 3. Log to Supabase
        self.supabase.insert("agent_outputs", {
            "interview_id": session_id,
            "agent_name": self.agent_name,
            "output": result
        })
        
        # 4. Publish results for Orchestrator/WebSockets
        self.redis.publish(self.output_event, {
            "session_id": session_id,
            "agent_name": self.agent_name,
            "output": result
        })

    async def evaluate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Core logic of the agent."""
        return {"status": "default_processed"}

    def health_check(self) -> Dict:
        return {"agent": self.agent_name, "status": "healthy"}
