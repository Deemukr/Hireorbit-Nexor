import json
import logging
from typing import Dict, Any
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent, InterviewEvent

logger = logging.getLogger(__name__)

class RAGKnowledgeBaseAgent(BaseAgent):
    """AGENT 8: KNOWLEDGE AGENT (RAG-based Retrieval & Verification)."""
    
    agent_name = "KnowledgeAgent"
    output_event = AgentOutputEvent.KNOWLEDGE_OUTPUT

    def retrieve(self, query: str, session_id: str):
        return {"results": [], "query": query}

    MOCK_KB = {
        "python": ["Python uses GIL", "CPython ref counting", "asyncio for concurrency"],
        "system_design": ["CAP theorem", "Horizontal scaling", "CDN reduces latency"],
    }

    async def evaluate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve relevant knowledge markers for the candidate's answer."""
        answer = data.get("answer", "").lower()
        results = []
        
        for topic, facts in self.MOCK_KB.items():
            if topic in answer:
                results.extend(facts[:2])
                
        return {
            "retrieved_context": results,
            "verification": "Grounded" if results else "Generic",
            "source": "Mock-Vector-DB"
        }
