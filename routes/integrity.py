"""routes/integrity.py — Integrity & Anti-Fraud API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from agents.integrity_agent import analyse_session_integrity, quick_answer_integrity
from agents.session_manager import get_session

router = APIRouter()


class QuickCheck(BaseModel):
    question: str
    answer: str
    round_num: int = 1
    session_id: str = ""


@router.post("/check-answer")
async def live_answer_integrity(data: QuickCheck):
    prior = []
    if data.session_id:
        session = get_session(data.session_id)
        if session:
            prior = session.get("all_answers", [])
    result = quick_answer_integrity(data.question, data.answer, data.round_num, prior)
    return result


@router.post("/analyse/{session_id}")
async def full_integrity_analysis(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    result = analyse_session_integrity(session)
    # Store in session
    from agents.session_manager import update_session
    update_session(session_id, {"integrity_score": result["integrity_score"],
                                "integrity_report": result})
    return result


@router.get("/report/{session_id}")
async def get_integrity_report(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    return session.get("integrity_report", {"error": "Not yet analysed. POST /integrity/analyse/{session_id} first."})
