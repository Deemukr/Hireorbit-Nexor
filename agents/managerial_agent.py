"""
agents/managerial_agent.py — AGENT 3: MANAGERIAL (Round 3)
============================================================
Responsibilities:
  • Select 7 questions: Lead track OR Developer track based on seniority
  • Evaluate ownership, delivery, leadership, conflict resolution
  • Score each answer 0–100
  • Feed weighted overall score (R1×20% + R2×45% + R3×35%)

Model: claude-sonnet-4-20250514
Bug fixed: MGMT_EVAL_SYSTEM was missing closing triple-quotes (v5 bug)
"""
import json
from config import get_anthropic_client, CLAUDE_MODEL, R1_WEIGHT, R2_WEIGHT, R3_WEIGHT, get_recommendation

LEAD_QUESTIONS = [
    "How do you translate a 3-month product roadmap into sprint tasks assigned based on each engineer's strengths and growth areas?",
    "A senior engineer has missed deliverables across 3 consecutive sprints. They're well-liked by the team. Walk me through exactly how you handle this.",
    "A key client changes core requirements 2 weeks before your publicly committed launch date. What is your exact escalation and replanning process?",
    "How do you prevent knowledge silos within your team? Describe your specific documentation, pairing, and cross-training practices.",
    "How do you track project health in real time — what metrics, what rituals, and at what point do you escalate?",
    "Your engineering team spans 3 time zones. How do you maintain cohesion, alignment, and culture without creating burnout?",
    "A hire from 3 months ago is clearly underperforming against agreed goals. They're a good person. What do you do, step by step?"
]

DEVELOPER_QUESTIONS = [
    "Walk me through your complete process from receiving a requirement to having it deployed, verified, and monitored in production.",
    "How do you define 'production-ready'? What is your personal exit checklist before you consider work complete?",
    "A critical bug is reported at 11 PM on a Friday before a public holiday. Walk me through your exact response, step by step.",
    "How do you balance shipping features quickly against managing technical debt when both feel genuinely urgent?",
    "Describe a time you strongly disagreed with an important architectural decision made by someone senior. What did you do?",
    "How do you give and receive code review feedback effectively? Describe a difficult code review scenario you navigated.",
    "What does your understanding of the full SDLC look like, and which phases have you fully owned end-to-end?"
]

# BUG FIX: closing triple-quotes were missing in v5
MGMT_EVAL_SYSTEM = """You are NexaHire, a senior leadership and delivery evaluator.

Evaluate the candidate's answer on 4 dimensions (0-25 each = 100 total):

1. RELEVANCE (0-25): Directly addresses the leadership/delivery question?
2. DEPTH (0-25): Shows real management experience, not just theory?
3. SPECIFICITY (0-25): Real examples with people, timelines, outcomes cited?
4. COMMUNICATION (0-25): Structured, clear, executive-level articulation?

Scoring guide:
- 90-100: Demonstrates genuine leadership depth — specific people, decisions, outcomes with impact
- 75-89:  Strong — real examples with solid judgment shown
- 60-74:  Adequate — understands concepts but lacks specific examples
- 45-59:  Weak — vague or theoretical, no concrete experience shown
- 0-44:   Does not demonstrate management capability

Return ONLY valid JSON. No markdown, no explanation outside JSON.

{
  "score": <0-100>,
  "relevance": <0-25>,
  "depth": <0-25>,
  "specificity": <0-25>,
  "communication": <0-25>,
  "verdict": "<one sentence assessment of this answer>",
  "behaviourTags": ["<tag1>", "<tag2>"],
  "reasoning": "<2 sentences about leadership signals or gaps shown>"
}

Behaviour tags — use only from this list:
Positive: Owns Outcomes, Data-Driven, Strategic Thinker, Team Builder, Decisive, Clear Communicator, Strong Examples, Delivery-Focused
Neutral:  Moderate Confidence, Professional Tone, Adequate Detail, Process-Aware
Concern:  Vague Answer, No Examples, Avoids Accountability, Theoretical Only, Stress Indicators"""


def get_questions(level: str) -> list:
    """Return questions for the seniority level."""
    lead_levels = {"lead", "manager", "director", "senior", "principal", "architect", "head"}
    return LEAD_QUESTIONS if any(l in level.lower() for l in lead_levels) else DEVELOPER_QUESTIONS


def evaluate_answer(question: str, answer: str, role: str, level: str) -> dict:
    """
    Evaluate a single managerial/delivery answer using Claude.
    Returns: {score, relevance, depth, specificity, communication, verdict, behaviourTags, reasoning}
    """
    client = get_anthropic_client()

    user_content = f"""Role being interviewed for: {role} (Level: {level})
Interview Round: Managerial/Delivery (Round 3)
Question: {question}
Candidate's Answer: {answer}

Evaluate this answer and return JSON as specified."""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=400,
        system=MGMT_EVAL_SYSTEM,
        messages=[{"role": "user", "content": user_content}]
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    result = json.loads(raw)
    result["score"] = min(100, max(0, int(result.get("score", 50))))
    return result


def generate_round_summary(round_answers: list, candidate_name: str, role: str,
                           level: str, r1_score: int, r2_score: int) -> dict:
    """Generate Round 3 summary and compute final weighted score."""
    client = get_anthropic_client()

    avg_score = round(sum(a["score"] for a in round_answers) / len(round_answers))

    # Weighted overall
    r3 = avg_score
    overall = round(r1_score * R1_WEIGHT + r2_score * R2_WEIGHT + r3 * R3_WEIGHT)
    recommendation = get_recommendation(overall)

    qa_text = "\n\n".join([
        f"Q{i+1}: {a['question']}\nA: {a['answer']}\nScore: {a['score']}/100\nVerdict: {a['verdict']}"
        for i, a in enumerate(round_answers)
    ])

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=450,
        messages=[{
            "role": "user",
            "content": f"""Generate a Round 3 (Managerial/Delivery) summary for {candidate_name} applying for {role} ({level}).

Round scores: R1={r1_score}% | R2={r2_score}% | R3={avg_score}%
Weighted overall: {overall}%
Recommendation: {recommendation}

Q&A Transcript:
{qa_text}

Write:
1. A 3-sentence leadership/delivery assessment with specific evidence from answers
2. Key behavioural signals (2 sentences)
3. Final recommendation rationale (1 sentence)

Be direct and cite actual answers."""
        }]
    )

    summary_text = message.content[0].text.strip()
    all_tags = list(set([tag for a in round_answers for tag in a.get("behaviourTags", [])]))

    return {
        "avg_score": avg_score,
        "overall_score": overall,
        "recommendation": recommendation,
        "r1_score": r1_score,
        "r2_score": r2_score,
        "r3_score": avg_score,
        "summary": summary_text,
        "behavioural_tags": all_tags[:8],
    }
