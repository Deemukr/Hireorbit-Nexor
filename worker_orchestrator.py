import asyncio
import logging
import signal
from agents.problem_solver_agent import ProblemSolverAgent
from agents.behavioural_agent import CommunicationAIAgent
from agents.behavioral_intelligence import BehavioralIntelligenceAgent
from agents.mood_stress_detection import MoodStressDetectionAgent
from agents.voice_ai_agent import VoiceAIAgent
from agents.video_ai_agent import VideoAIAgent
from agents.scoring_engine import ScoringEngine
from agents.decision_agent import DecisionAgent
from agents.rag_knowledge_base import RAGKnowledgeBaseAgent
from agents.anti_cheat_integrity import AntiCheatIntegrityAgent

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("WorkerOrchestrator")

async def run_workers():
    """Start all 10 specialized agents in parallel."""
    
    agents = [
        ProblemSolverAgent(),
        CommunicationAIAgent(),
        BehavioralIntelligenceAgent(),
        MoodStressDetectionAgent(),
        VoiceAIAgent(),
        VideoAIAgent(),
        ScoringEngine(),
        DecisionAgent(),
        RAGKnowledgeBaseAgent(),
        AntiCheatIntegrityAgent()
    ]
    
    # Create tasks for each agent
    tasks = [asyncio.create_task(agent.run()) for agent in agents]
    
    logger.info(f"Successfully launched {len(agents)} parallel agents.")
    
    # Wait for all tasks to complete (they run forever)
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        logger.info("Workers shutting down...")
    except Exception as e:
        logger.error(f"Worker Orchestrator Error: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(run_workers())
    except KeyboardInterrupt:
        pass
