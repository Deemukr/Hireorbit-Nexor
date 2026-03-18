"""
agents/integrity_agent.py — AGENT 8: INTEGRITY & ANTI-FRAUD ENGINE
====================================================================
NEW in NexaHire v5.
Responsibilities:
  • Proxy candidate detection (answer depth vs CV mismatch)
  • AI-coached answer detection (fluency anomalies, scripted cadence)
  • Cross-round consistency scoring
  • Produce 0-100 integrity score with flag level and rationale

Bug fixed: import of CLAUDE_FAST was missing from config (v5 bug)
"""
import json
from config import get_anthropic_client, CLAUDE_MODEL, CLAUDE_FAST, get_integrity_flag

INTEGRITY_SYSTEM = """You are Nexora's integrity analysis engine. You analyse interview data to detect fraud, coaching, and proxy candidate signals.

Assess the following dimensions (each 0-25, total = integrity score out of 100):

1. ANSWER AUTHENTICITY (0-25): Do answers feel genuinely personal? Scripted/generic = low score.
2. CV CONSISTENCY (0-25): Do interview answers match claimed experience? Major gaps = low score.
3. CROSS-ROUND CONSISTENCY (0-25): Are claims consistent across R1, R2, R3? Contradictions = low score.
4. KNOWLEDGE DEPTH (0-25): Does technical depth in R2 match CV level? Shallow R2 vs strong CV = low score.

Return ONLY valid JSON:
{
  "integrity_score": <0-100>,
  "authenticity": <0-25>,
  "cv_consistency": <0-25>,
  "cross_round_consistency": <0-25>,
  "knowledge_depth": <0-25>,
  "flag_level": "<Clear|Review Recommended|High Risk — Manual Review Required>",
  "signals": ["<signal1>", "<signal2>"],
  "rationale": "<3 sentences explaining the score with specific evidence>",
  "proxy_probability": "<Low|Medium|High>",
  "coaching_probability": "<Low|Medium|High>"
}"""


def analyse_session_integrity(session: dict) -> dict:
    """
    Run full integrity analysis on a completed session.
    Returns full integrity report dict.
    """
    client = get_anthropic_client()

    answers  = session.get("all_answers", [])
    resume   = session.get("resume_text", "Not provided")
    r1s      = session.get("r1_score", 0)
    r2s      = session.get("r2_score", 0)
    r3s      = session.get("r3_score", 0)
    tags     = session.get("all_behaviour_tags", [])

    answer_summary = "\n\n".join([
        f"[R{a['round']} Q{a['qi']+1}] Score:{a['score']}/100\n"
        f"Q: {a['question']}\nA: {a['answer']}\nVerdict: {a.get('verdict', '')}"
        for a in answers[:18]
    ])

    content = f"""Candidate CV / Resume:
{resume[:1500]}

Interview Scores: R1={r1s}% | R2={r2s}% | R3={r3s}%
Behavioural Tags: {', '.join(tags)}

Answer Transcript (sample):
{answer_summary}

Analyse integrity and return JSON."""

    msg = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=600,
        system=INTEGRITY_SYSTEM,
        messages=[{"role": "user", "content": content}]
    )

    raw = msg.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    result = json.loads(raw)
    result["integrity_score"] = min(100, max(0, int(result.get("integrity_score", 70))))
    result["flag_level"] = get_integrity_flag(result["integrity_score"])
    return result


def quick_answer_integrity(question: str, answer: str, round_num: int, prior_answers: list) -> dict:
    """
    Per-answer live integrity check using fast model (Haiku).
    Returns {authenticity_flag, anomaly, note}
    Bug fixed: now correctly uses CLAUDE_FAST imported from config
    """
    client = get_anthropic_client()

    prior_ctx = ""
    if prior_answers:
        prior_ctx = "Prior answers (for consistency check):\n" + "\n".join([
            f"- {a.get('question', '')[:80]}: {str(a.get('answer', ''))[:120]}"
            for a in prior_answers[-4:]
        ])

    msg = client.messages.create(
        model=CLAUDE_FAST,   # BUG FIX: was referencing undefined variable in v5
        max_tokens=200,
        messages=[{"role": "user", "content": f"""Quick integrity check for Round {round_num} answer.

Question: {question}
Answer: {answer}
{prior_ctx}

Return ONLY JSON:
{{"authenticity_flag": "<Normal|Suspicious|High Risk>", "anomaly": "<none|scripted_tone|inconsistency|coaching_signal|knowledge_gap>", "note": "<one sentence>"}}"""}]
    )

    raw = msg.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    try:
        return json.loads(raw)
    except Exception:
        return {"authenticity_flag": "Normal", "anomaly": "none", "note": ""}
