"""
agents/screening_agent.py — AGENT 1: SCREENING (Round 1)
=========================================================
Responsibilities:
  • Ask 7 structured screening questions
  • Evaluate every answer: Relevance + Depth + Specificity + Communication (25 pts each = 100)
  • Enforce ≥60% pass gate before Round 2
  • Generate round summary with behavioural signals

Model: claude-sonnet-4-20250514
"""
import json
from config import get_anthropic_client, CLAUDE_MODEL, R1_PASS_THRESHOLD

SCREENING_QUESTIONS = [
    "Please introduce yourself — tell me your full name, current or most recent role, and give a brief 2-minute summary of your career journey so far.",
    "Walk me through your educational background and any certifications that are directly relevant to this role.",
    "What is your current notice period, and when could you realistically start if selected?",
    "How many years of total professional experience do you have, and how much of that is specifically in {primary_tech}?",
    "Tell me about the project you are most proud of. What was your specific contribution, the challenges you faced, and the measurable outcome?",
    "How would you rate your communication and collaboration skills? Describe a real situation where communication was critical to a project's success.",
    "What CTC or salary range are you targeting, and how flexible are you within the advertised range of {ctc}?"
]

EVAL_SYSTEM_PROMPT = """You are NexaHire, a senior HR AI evaluator conducting a structured screening interview.

Evaluate the candidate's answer on exactly 4 dimensions (0-25 points each, total = score out of 100):

1. RELEVANCE (0-25): Does the answer directly address the question asked?
2. DEPTH (0-25): Does it show genuine substance, not just surface-level comments?
3. SPECIFICITY (0-25): Are real examples, dates, numbers, or measurable outcomes cited?
4. COMMUNICATION (0-25): Is it structured, clear, and professionally expressed?

Scoring guide:
- 90-100: Exceptional — specific, structured, expert-level answer with clear outcomes
- 75-89:  Strong — solid answer with good examples and clarity
- 60-74:  Adequate — covers basics but lacks depth or specifics
- 45-59:  Weak — vague or incomplete, missing key elements
- 0-44:   Poor — does not address the question or very short/generic

Return ONLY valid JSON. No markdown, no explanation outside JSON.

{
  "score": <integer 0-100>,
  "relevance": <integer 0-25>,
  "depth": <integer 0-25>,
  "specificity": <integer 0-25>,
  "communication": <integer 0-25>,
  "verdict": "<one clear sentence evaluating this answer>",
  "behaviourTags": ["<tag1>", "<tag2>"],
  "reasoning": "<2 sentences explaining the score, citing specific strengths or gaps>"
}

Behaviour tags — use only from this list:
Positive: High Confidence, Strong Examples, Team Player, Authentic, Enthusiastic, Owns Outcomes, Data-Driven, Specific Answer
Neutral:  Moderate Confidence, Professional Tone, Adequate Detail, Balanced
Concern:  Hesitant, Vague Answer, No Examples, Low Confidence, Stress Indicators, Inconsistent"""


def get_question(index: int, primary_tech: str = "your primary technology", ctc: str = "the advertised range") -> str:
    """Return the question at this index with placeholders filled."""
    if index >= len(SCREENING_QUESTIONS):
        raise IndexError(f"Question index {index} out of range (max {len(SCREENING_QUESTIONS)-1})")
    return SCREENING_QUESTIONS[index].replace("{primary_tech}", primary_tech).replace("{ctc}", ctc)


def evaluate_answer(question: str, answer: str, role: str, org: str) -> dict:
    """
    Evaluate a single screening answer using Claude.
    Returns: {score, relevance, depth, specificity, communication, verdict, behaviourTags, reasoning}
    """
    client = get_anthropic_client()

    user_content = f"""Role being interviewed for: {role} at {org}
Interview Round: Screening (Round 1)
Question: {question}
Candidate's Answer: {answer}

Evaluate this answer and return JSON as specified."""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=400,
        system=EVAL_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}]
    )

    raw = message.content[0].text.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    result = json.loads(raw)
    # Ensure score is capped
    result["score"] = min(100, max(0, int(result.get("score", 50))))
    return result


def generate_round_summary(round_answers: list, candidate_name: str, role: str) -> dict:
    """
    Generate a Round 1 summary after all 7 questions are answered.
    Returns: {avg_score, passed, summary, behavioural_profile, recommendation}
    """
    client = get_anthropic_client()

    avg_score = round(sum(a["score"] for a in round_answers) / len(round_answers))
    passed = avg_score >= R1_PASS_THRESHOLD

    qa_text = "\n\n".join([
        f"Q{i+1}: {a['question']}\nA: {a['answer']}\nScore: {a['score']}/100\nVerdict: {a['verdict']}"
        for i, a in enumerate(round_answers)
    ])

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=400,
        messages=[{
            "role": "user",
            "content": f"""Generate a screening round summary for {candidate_name} applying for {role}.

Average score: {avg_score}/100. {'PASSED' if passed else 'FAILED'} (threshold: {R1_PASS_THRESHOLD}%).

Q&A Transcript:
{qa_text}

Write:
1. A 3-sentence overall summary of screening performance
2. Key behavioural observations (2 sentences)
3. Readiness for technical round (1 sentence)

Be direct and specific. Reference actual answers."""
        }]
    )

    summary_text = message.content[0].text.strip()
    all_tags = list(set([tag for a in round_answers for tag in a.get("behaviourTags", [])]))

    return {
        "avg_score": avg_score,
        "passed": passed,
        "threshold": R1_PASS_THRESHOLD,
        "summary": summary_text,
        "behavioural_tags": all_tags[:8],
        "recommendation": "Advance to Round 2" if passed else f"Interview concluded — score {avg_score}% below {R1_PASS_THRESHOLD}% threshold"
    }
