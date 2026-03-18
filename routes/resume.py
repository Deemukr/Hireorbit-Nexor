"""routes/resume.py"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
router = APIRouter()

class JDMatchRequest(BaseModel):
    session_id: str
    resume_text: str
    jd_text: str
    role: str = ""

@router.post("/upload")
async def upload_resume(file: UploadFile = File(...), session_id: str = Form(""), role: str = Form("")):
    try:
        content = await file.read()
        text = content.decode("utf-8", errors="ignore")[:4000]
        from agents import resume_agent
        result = resume_agent.parse_resume(text, role)
        if session_id:
            from agents import session_manager
            session_manager.update_session(session_id, {"resume_text": text, "candidate_name": result.get("candidate_name","Candidate")})
        return {"success": True, "parsed": result, "filename": file.filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/jd-match")
async def jd_match(req: JDMatchRequest):
    try:
        from agents import resume_agent
        skills = resume_agent.extract_skills_fast(req.resume_text)
        result = resume_agent.jd_match(req.resume_text, req.jd_text, skills)
        if req.session_id:
            from agents import session_manager
            session_manager.update_session(req.session_id, {"match_score": result.get("match_score", 0)})
        return {"success": True, "match": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
