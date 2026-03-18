from enum import Enum

class InterviewEvent(str, Enum):
    INTERVIEW_STARTED = "interview.started"
    CANDIDATE_RESPONSE = "candidate.response"
    AUDIO_TRANSCRIBED = "audio.transcribed"
    CODE_SUBMITTED = "code.submitted"
    EMOTION_DETECTED = "emotion.detected"
    EVALUATION_UPDATED = "evaluation.updated"
    SCORE_UPDATED = "score.updated"
    ROUND_COMPLETED = "round.completed"
    INTERVIEW_FINALIZED = "interview.finalized"

class AgentOutputEvent(str, Enum):
    KNOWLEDGE_OUTPUT = "agent.knowledge.output"
    PROBLEM_SOLVER_OUTPUT = "agent.problem_solver.output"
    COMMUNICATION_OUTPUT = "agent.communication.output"
    BEHAVIORAL_OUTPUT = "agent.behavioral.output"
    MOOD_OUTPUT = "agent.mood.output"
    VOICE_OUTPUT = "agent.voice.output"
    VIDEO_OUTPUT = "agent.video.output"
    RAG_OUTPUT = "agent.rag.output"
    SCORING_OUTPUT = "agent.scoring.output"
    DECISION_OUTPUT = "agent.decision.output"
    INTEGRITY_OUTPUT = "agent.integrity.output"
