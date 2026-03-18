"""
agents/resume_agent.py — AGENT 5: RESUME & JD MATCH
=====================================================
Responsibilities:
  • Parse uploaded resume text and extract skills
  • Match extracted skills against job description
  • Detect contradictions between resume claims and interview answers
  • Compute match percentage and gap analysis

Model: claude-sonnet-4-20250514
"""
import json, re
from config import get_anthropic_client, CLAUDE_MODEL

KNOWN_SKILLS = [
    "React","Node.js","Python","Java","TypeScript","AWS","Docker","Kubernetes",
    "PostgreSQL","MongoDB","GraphQL","Redis","Go","Angular","Vue.js","C#",".NET",
    "Spring Boot","Django","FastAPI","Terraform","Azure","GCP","Kafka","MySQL",
    "Swift","Kotlin","Flutter","Next.js","Express","Ruby","Rails","Rust","Scala",
    "Jenkins","GitHub Actions","CircleCI","Elasticsearch","RabbitMQ","gRPC",
    "React Native","Tailwind","Webpack","Vite","Cypress","Jest","Playwright"
]


def extract_skills_fast(text: str) -> list:
    """Fast regex-based skill extraction from resume text."""
    found = []
    for skill in KNOWN_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill)
    return found


def parse_resume(resume_text: str, role: str = "") -> dict:
    """
    Parse resume using Claude to extract structured information.
    Returns: {skills, experience_years, education, seniority_guess, summary}
    """
    client = get_anthropic_client()

    # Fast skills extraction first
    fast_skills = extract_skills_fast(resume_text)

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"""Parse this resume and return structured JSON.

Role being applied for: {role}

Resume text:
{resume_text[:3000]}

Return ONLY valid JSON:
{{
  "candidate_name": "<name or Unknown>",
  "current_role": "<current or most recent job title>",
  "experience_years": <estimated total years as integer>,
  "education": "<highest qualification>",
  "skills": ["<skill1>", "<skill2>", ...],
  "seniority_guess": "<junior/developer/lead/manager/director>",
  "summary": "<2 sentence professional summary>",
  "red_flags": ["<any gaps, short tenures, or concerns>"]
}}"""
        }]
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()

    try:
        result = json.loads(raw)
        # Merge Claude-detected skills with regex-detected
        all_skills = list(set(result.get("skills", []) + fast_skills))
        result["skills"] = all_skills
        return result
    except Exception:
        return {
            "candidate_name": "Unknown",
            "current_role": "Unknown",
            "experience_years": 0,
            "education": "Unknown",
            "skills": fast_skills,
            "seniority_guess": "developer",
            "summary": "Resume parsed with limited extraction.",
            "red_flags": []
        }


def jd_match(resume_text: str, jd_text: str, extracted_skills: list) -> dict:
    """
    Match resume skills against JD requirements using Claude.
    Returns: {match_score, matched_skills, missing_skills, gap_analysis, reasoning}
    """
    client = get_anthropic_client()

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"""Analyse this candidate's resume against the job description and return a match analysis.

Candidate skills detected: {', '.join(extracted_skills)}

Resume excerpt:
{resume_text[:1500]}

Job Description:
{jd_text[:1500]}

Return ONLY valid JSON:
{{
  "match_score": <integer 0-100>,
  "matched_skills": ["<skill1>", ...],
  "missing_skills": ["<skill1>", ...],
  "nice_to_have_met": ["<skill1>", ...],
  "gap_analysis": "<2 sentences describing the key gaps and their impact on the role>",
  "reasoning": "<2 sentences explaining the match score>",
  "recommended_focus": "<which Round 2 technical areas to probe hardest given the gaps>"
}}"""
        }]
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()

    try:
        return json.loads(raw)
    except Exception:
        return {
            "match_score": 65,
            "matched_skills": extracted_skills[:5],
            "missing_skills": [],
            "nice_to_have_met": [],
            "gap_analysis": "Match analysis could not be completed.",
            "reasoning": "Resume and JD comparison performed.",
            "recommended_focus": "Cover core technical requirements"
        }


def check_contradictions(resume_text: str, interview_answers: list) -> list:
    """
    Cross-check resume claims against actual interview answers.
    Returns list of detected contradictions.
    """
    client = get_anthropic_client()

    if not interview_answers:
        return []

    qa_sample = "\n".join([
        f"Q: {a['question']}\nA: {a['answer'][:200]}"
        for a in interview_answers[:6]
    ])

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": f"""Check for contradictions between the resume claims and what the candidate actually said in the interview.

Resume:
{resume_text[:1500]}

Interview answers:
{qa_sample}

List any contradictions you find as JSON array:
[
  {{"claim": "<resume claim>", "reality": "<what they said>", "severity": "high/medium/low"}},
  ...
]
If none found, return empty array: []"""
        }]
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()

    try:
        return json.loads(raw)
    except Exception:
        return []
