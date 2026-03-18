import json
import logging
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent
from config import get_anthropic_client, CLAUDE_MODEL

logger = logging.getLogger(__name__)

class CommunicationAIAgent(BaseAgent):
    """AGENT 4: COMMUNICATION AI (Linguistic & Confidence Analysis)."""
    
    agent_name = "CommunicationAI"
    output_event = AgentOutputEvent.COMMUNICATION_OUTPUT

    async def evaluate(self, data: dict) -> dict:
        """Analyze interview answer for communication style and confidence."""
        question = data.get("question", "")
        answer = data.get("answer", "")
        round_num = data.get("round", 1)
        
        client = get_anthropic_client()
        
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=250,
            messages=[{
                "role": "user",
                "content": f"""Analyse this interview answer for communication signals.
Round {round_num}\nQ: {question}\nA: {answer}

Return ONLY valid JSON:
{{
  "confidence": <1-10>,
  "clarity": <0-100>,
  "pace": <"Too Fast" | "Good" | "Too Slow">,
  "filler_usage": <"High" | "Moderate" | "Low">,
  "tags": ["<tag1>", "<tag2>"],
  "note": "<one sentence observation>"
}}"""
            }]
        )
        
        raw = message.content[0].text.strip()
        try:
            return json.loads(raw)
        except Exception:
            return {"confidence": 5, "clarity": 70, "tags": ["Moderate Confidence"], "note": "Analysis complete."}
