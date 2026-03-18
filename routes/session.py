"""routes/session.py"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
router = APIRouter()

class SessionConfig(BaseModel):
    org: str = "Organisation"
    role: str = "Position"
    level: str = "developer"
    sector: str = "IT"
    techs: List[str] = []
    hr_email: str = "hr@company.com"
    ctc: str = "Negotiable"
    eval_mode: str = "production"
    candidate_name: str = "Candidate"
    candidate_email: str = ""
    platform: str = "jitsi"
    resume_text: str = ""
    match_score: int = 0

@router.post("/new")
async def new_session(config: SessionConfig):
    try:
        from agents import session_manager
        session = session_manager.create_session(config.model_dump())
        return {"success": True, "session_id": session["session_id"], "room_url": session["room_url"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{session_id}")
async def get_session(session_id: str):
    from agents import session_manager
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"success": True, "session": session}

@router.get("/")
async def list_sessions():
    from agents import session_manager
    return {"success": True, "sessions": session_manager.get_all_sessions()}
