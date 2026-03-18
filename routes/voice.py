"""
routes/voice.py — VOICE ENGINE (NEW in NexaHire v5)
=====================================================
Architecture:
  • Input:  Browser Web Speech API (SpeechRecognition) — Safari iPhone, Chrome
  • Output: Browser SpeechSynthesis API (TTS) — built-in, free, offline-capable
  • Server: Anthropic streaming for real-time AI responses

This gives full voice interview capability on iPhone 16 Pro Max
with ZERO additional cost or external TTS service.

Endpoints:
  POST /api/voice/transcribe    — Convert speech text to evaluated answer
  POST /api/voice/speak-text    — Return text optimised for TTS
  GET  /api/voice/capabilities  — What voice features are available
  POST /api/voice/stream        — Server-sent events for streaming AI response
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import json

router = APIRouter()


class VoiceEvalRequest(BaseModel):
    session_id: str
    round: int
    qi: int
    question: str
    spoken_answer: str       # Raw transcribed text from Web Speech API
    role: str
    org: str
    sector: str = "IT"
    level: str = "developer"
    techs: list = []
    confidence_score: float = 1.0   # From SpeechRecognition.confidence


class SpeakRequest(BaseModel):
    text: str
    voice_style: str = "interviewer"   # interviewer | friendly | formal


class StreamRequest(BaseModel):
    session_id: str
    prompt: str
    context: str = ""


@router.get("/capabilities")
async def get_voice_capabilities():
    """
    Returns what's needed for the frontend to set up voice mode.
    Frontend uses these to configure Web Speech API.
    """
    return {
        "speech_recognition": {
            "api": "Web Speech API (SpeechRecognition)",
            "supported_browsers": ["Safari (iPhone/iPad)", "Chrome", "Edge"],
            "note": "Works natively on iPhone 16 Pro Max Safari — no extra setup",
            "setup": {
                "language": "en-IN",       # Indian English — best for Hyderabad candidates
                "alternatives": ["en-US", "en-GB"],
                "continuous": False,        # One answer at a time
                "interim_results": True,    # Show live transcription
            }
        },
        "text_to_speech": {
            "api": "Web SpeechSynthesis API",
            "supported": "All modern browsers",
            "recommended_voice": "en-IN",
            "rate": 0.9,
            "pitch": 1.0,
            "note": "Built-in, free, works offline"
        },
        "voice_interview_flow": [
            "1. Interviewer question appears + is spoken aloud (TTS)",
            "2. Candidate taps mic button to start recording",
            "3. Speech captured live with interim transcription shown",
            "4. Candidate taps stop (or silence detected)",
            "5. Transcribed answer sent to /api/voice/evaluate",
            "6. AI evaluation result returned",
            "7. Score + feedback spoken aloud + displayed",
            "8. Next question asked"
        ]
    }


@router.post("/evaluate")
async def voice_evaluate(req: VoiceEvalRequest):
    """
    Evaluate a voice-transcribed answer.
    Same as /api/interview/evaluate but accepts spoken_answer
    and applies a transcription confidence adjustment.
    """
    try:
        # Clean up transcription artifacts
        cleaned_answer = _clean_transcription(req.spoken_answer)

        # Low confidence transcription — flag it but still evaluate
        transcription_note = ""
        if req.confidence_score < 0.75:
            transcription_note = f"[Note: Speech recognition confidence {req.confidence_score:.0%} — answer may contain transcription errors]"
            cleaned_answer = cleaned_answer + " " + transcription_note

        # Route to correct agent (same as text evaluation)
        from agents import session_manager

        if req.round == 1:
            from agents import screening_agent
            result = screening_agent.evaluate_answer(req.question, cleaned_answer, req.role, req.org)
        elif req.round == 2:
            from agents import technical_agent
            result = technical_agent.evaluate_answer(req.question, cleaned_answer, req.role, req.sector, req.techs)
        else:
            from agents import managerial_agent
            result = managerial_agent.evaluate_answer(req.question, cleaned_answer, req.role, req.level)

        session_manager.record_answer(req.session_id, req.round, req.qi, req.question, cleaned_answer, result)

        # Add voice metadata
        result["voice_metadata"] = {
            "original_transcript": req.spoken_answer,
            "cleaned_transcript": cleaned_answer,
            "confidence": req.confidence_score,
            "transcription_flagged": req.confidence_score < 0.75
        }

        # Generate TTS-friendly feedback text
        result["tts_feedback"] = _make_tts_text(result)

        return {"success": True, "evaluation": result, "answered_text": cleaned_answer}

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=f"Production Mode Error: {ve}. Please ensure ANTHROPIC_API_KEY is configured.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/speak-text")
async def speak_text(req: SpeakRequest):
    """
    Return text optimised for TTS pronunciation.
    Frontend reads this text using browser SpeechSynthesis.
    """
    text = req.text

    # Clean up for TTS — remove symbols that TTS reads oddly
    tts_replacements = {
        "R1": "Round 1",
        "R2": "Round 2",
        "R3": "Round 3",
        "COBOL": "Cobol",
        "JCL": "Jay-C-L",
        "DB2": "D-B-2",
        "SDLC": "S-D-L-C",
        "BRD": "B-R-D",
        "→": "",
        "•": "",
        "═": "",
        "║": "",
        "%": " percent",
        "/100": " out of 100",
    }
    for old, new in tts_replacements.items():
        text = text.replace(old, new)

    voice_config = {
        "interviewer": {"rate": 0.9, "pitch": 1.0, "lang": "en-IN"},
        "friendly":    {"rate": 1.0, "pitch": 1.05, "lang": "en-IN"},
        "formal":      {"rate": 0.85, "pitch": 0.95, "lang": "en-GB"},
    }.get(req.voice_style, {"rate": 0.9, "pitch": 1.0, "lang": "en-IN"})

    return {
        "tts_text": text,
        "voice_config": voice_config
    }


@router.post("/stream")
async def stream_response(req: StreamRequest):
    """
    Stream a live AI response using Anthropic streaming.
    Returns Server-Sent Events (SSE) — frontend reads chunks as they arrive.
    Use for: next question announcement, live feedback narration.
    """
    try:
        from config import get_anthropic_client, CLAUDE_FAST

        client = get_anthropic_client()

        def generate():
            with client.messages.stream(
                model=CLAUDE_FAST,
                max_tokens=300,
                system="You are NexaHire, a professional AI interviewer. Respond concisely and clearly. Your response will be read aloud.",
                messages=[{"role": "user", "content": req.prompt}]
            ) as stream:
                for text in stream.text_stream:
                    yield f"data: {json.dumps({'text': text})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=f"Streaming Error: {ve}. Key required for production.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Helpers ───────────────────────────────────────────────────

def _clean_transcription(text: str) -> str:
    """Clean common Web Speech API transcription artifacts."""
    # Remove filler words that throw off scoring
    fillers = [" um ", " uh ", " er ", " ah ", " like I said ", " you know "]
    result = " " + text + " "
    for f in fillers:
        result = result.replace(f, " ")

    # Fix common mis-transcriptions for Indian English tech terms
    corrections = {
        "sequel": "SQL",
        "pie thon": "Python",
        "fast api": "FastAPI",
        "get hub": "GitHub",
        "react js": "ReactJS",
        "no js": "Node.js",
    }
    result_lower = result.lower()
    for wrong, right in corrections.items():
        result_lower = result_lower.replace(wrong, right)

    return result.strip()


def _make_tts_text(eval_result: dict) -> str:
    """Generate short TTS-friendly feedback from evaluation result."""
    score = eval_result.get("score", 0)
    verdict = eval_result.get("verdict", "")

    if score >= 85:
        opener = "Excellent answer."
    elif score >= 70:
        opener = "Good response."
    elif score >= 55:
        opener = "Thank you for your answer."
    else:
        opener = "I see."

    # Keep it short — 1-2 sentences max for TTS
    feedback = verdict.split(".")[0] if verdict else ""
    return f"{opener} {feedback}. Moving to the next question.".strip()
