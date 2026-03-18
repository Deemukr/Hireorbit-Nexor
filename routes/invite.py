"""routes/invite.py"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from config import JITSI_BASE_URL
router = APIRouter()

class InviteRequest(BaseModel):
    session_id: str
    candidate_name: str
    candidate_email: str
    interview_datetime: str
    org: str
    role: str
    hr_email: str
    platform: str = "jitsi"

@router.post("/create")
async def create_invite(req: InviteRequest):
    try:
        room = f"NexaHire-{req.session_id}"
        meet_line = f"📹 Video Link: {JITSI_BASE_URL}/{room} (Chrome — no download, no account needed)"
        if req.platform == "teams":
            meet_line = "🟦 Microsoft Teams — link shared via calendar invite"
        elif req.platform == "gmeet":
            meet_line = "📲 Google Meet — link shared via Google Calendar"
        elif req.platform == "phone":
            meet_line = "📞 AI Phone Interview — our agent will call your registered number"

        subject = f"Interview Invitation — {req.role} at {req.org} | {req.interview_datetime}"
        body = f"""Dear {req.candidate_name},

You are invited for the {req.role} position at {req.org}.

Date & Time   : {req.interview_datetime}
Format        : 3-Round AI Interview (Screening → Technical → Managerial)
Duration      : 45–60 minutes
Session ID    : {room}

{meet_line}

Interview Structure:
• Round 1 — Screening (7 Qs, ~15 min): Communication, background, career overview
• Round 2 — Technical (10 Qs, ~25 min): Role-specific technical Q&A and real scenarios
• Round 3 — Managerial (7 Qs, ~15 min): Delivery, ownership, leadership

Checklist: Quiet room · Camera & mic working · Stable internet · Chrome browser

Contact {req.hr_email} at least 24 hours in advance to reschedule.

Warm regards,
Talent Acquisition Team
{req.org} · {req.hr_email}

─────────────────────────────────────────────
Powered by NexaHire AI · Session: {room}"""

        return {
            "success": True,
            "subject": subject,
            "body": body,
            "room_url": f"{JITSI_BASE_URL}/{room}",
            "session_room": room
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
