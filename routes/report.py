"""routes/report.py — Report generation & email endpoints"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os, smtplib, ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

router = APIRouter()


class ReportRequest(BaseModel):
    session_id: str


class EmailReportRequest(BaseModel):
    session_id: str
    to_email: Optional[str] = None   # override recipient; falls back to session hr_email


@router.post("/generate")
async def generate_report(req: ReportRequest):
    """Generate the full HR report for a completed interview session."""
    try:
        from agents import session_manager
        from agents.report_agent import generate_full_report

        session = session_manager.get_session(req.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        if session.get("status") not in ("complete", "r2_complete", "r1_complete"):
            raise HTTPException(status_code=400, detail="Interview not yet complete enough to generate report")

        report = generate_full_report(session)
        session_manager.update_session(req.session_id, {
            "report_generated": True,
            "final_report": report
        })
        return {"success": True, "report": report}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/email")
async def email_report(req: EmailReportRequest):
    """
    Email the interview report to HR.
    Requires SMTP_HOST / SMTP_USER / SMTP_PASS in .env.
    Returns success:false (not 500) when SMTP is not configured.
    """
    # ── Check SMTP config ───────────────────────────────────────
    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user)

    if not all([smtp_host, smtp_user, smtp_pass]):
        return {
            "success": False,
            "reason": (
                "SMTP not configured — add SMTP_HOST, SMTP_USER, SMTP_PASS to .env. "
                "For Gmail: enable 2FA and create an App Password at myaccount.google.com/apppasswords"
            )
        }

    # ── Get session & report ────────────────────────────────────
    try:
        from agents import session_manager
        from agents.report_agent import generate_full_report

        session = session_manager.get_session(req.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Generate report if not already done
        if not session.get("report_generated"):
            if session.get("status") not in ("complete", "r2_complete", "r1_complete"):
                raise HTTPException(status_code=400, detail="Interview not complete enough to generate report")
            report = generate_full_report(session)
            session_manager.update_session(req.session_id, {"report_generated": True, "final_report": report})
        else:
            report = session.get("final_report") or {}

        # Safety net: if report is None or empty (e.g. Claude credits exhausted), build a minimal fallback
        if not report:
            report = {
                "report_text": (
                    f"NexaHire Assessment Report\n"
                    f"{'='*40}\n"
                    f"Candidate : {session.get('candidate_name', 'Candidate')}\n"
                    f"Role      : {session.get('role', 'Position')} at {session.get('org', 'Org')}\n"
                    f"Session   : {req.session_id}\n"
                    f"R1 Score  : {session.get('r1_score', 0)}%\n"
                    f"R2 Score  : {session.get('r2_score', 0)}%\n"
                    f"R3 Score  : {session.get('r3_score', 0)}%\n"
                    f"Overall   : {session.get('overall_score', 0)}%\n"
                    f"Result    : {session.get('recommendation', 'Pending')}\n"
                    f"\nNote: Full AI narrative unavailable (API credits). Raw scores above are accurate.\n"
                ),
                "email_subject": None,
                "recommendation": session.get("recommendation", "Pending"),
            }

        # ── Build email ──────────────────────────────────────────
        to_email = (
            req.to_email
            or session.get("hr_email")
            or os.getenv("HR_DEFAULT_EMAIL", "")
        )
        if not to_email:
            raise HTTPException(status_code=400, detail="No HR email found. Pass to_email in the request or set HR_DEFAULT_EMAIL in .env")

        subject = report.get("email_subject") or f"NexaHire Report — {session.get('candidate_name', 'Candidate')} | {session.get('role', 'Position')} | {req.session_id}"
        report_text = report.get("report_text") or report.get("email_body") or f"Interview report for session {req.session_id}. Please check the admin dashboard."

        # Plain-text version
        plain_body = report_text

        # HTML version — wrap in a simple card
        html_body = f"""
<html><body style="font-family:Arial,sans-serif;background:#f5f5f5;padding:24px">
<div style="max-width:680px;margin:0 auto;background:#fff;border-radius:12px;padding:32px;box-shadow:0 2px 8px rgba(0,0,0,.08)">
  <div style="text-align:center;margin-bottom:24px">
    <h2 style="color:#0a7aff;margin:0">NexaHire AI Platform</h2>
    <p style="color:#888;font-size:13px;margin:4px 0">Interview Assessment Report · Powered by Nexora</p>
  </div>
  <pre style="white-space:pre-wrap;font-family:monospace;font-size:12px;background:#f8f8f8;padding:16px;border-radius:8px;border:1px solid #e0e0e0">{report_text}</pre>
  <hr style="margin:24px 0;border:none;border-top:1px solid #eee">
  <p style="color:#aaa;font-size:11px;text-align:center">Sent by NexaHire AI · Session {req.session_id}</p>
</div>
</body></html>"""

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = smtp_from
        msg["To"]      = to_email
        msg.attach(MIMEText(plain_body, "plain"))
        msg.attach(MIMEText(html_body,  "html"))

        # ── Send ─────────────────────────────────────────────────
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            server.starttls(context=context)
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_from, to_email, msg.as_string())

        return {
            "success": True,
            "message": f"Report emailed to {to_email}",
            "session_id": req.session_id,
            "recipient": to_email
        }

    except HTTPException:
        raise
    except smtplib.SMTPAuthenticationError:
        return {
            "success": False,
            "reason": "SMTP authentication failed — check SMTP_USER and SMTP_PASS. For Gmail, use an App Password (not your account password)."
        }
    except smtplib.SMTPException as e:
        return {"success": False, "reason": f"SMTP error: {str(e)}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}")
async def get_report(session_id: str):
    """Retrieve a previously generated report."""
    from agents import session_manager
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.get("report_generated"):
        raise HTTPException(status_code=404, detail="Report not yet generated. POST /api/report/generate first.")
    return {"success": True, "report": session.get("final_report")}
