"""
agents/pipeline_agent.py — AGENT 9: CANDIDATE PIPELINE MANAGER
================================================================
NEW in NexaHire v5.
Responsibilities:
  • Manage multi-candidate profile list for a role/job
  • Sort and filter candidates by score, tech stack, status, recommendation
  • Categorise candidates by tech stack match against job requirements
  • Provide ranked shortlist for HR dashboard
  • Support bulk operations (shortlist, reject, hold)
  • Export pipeline summary
"""
from datetime import datetime
from typing import Optional
import json
from config import TECH_STACKS, PIPELINE_STATUSES, get_anthropic_client, CLAUDE_FAST

# In-memory pipeline store {job_id: {job_info, candidates: [...]}}
PIPELINES: dict = {}


# ── Job Management ────────────────────────────────────────

def create_job(job_id: str, title: str, org: str, sector: str,
               required_techs: list, level: str, hr_email: str) -> dict:
    job = {
        "job_id":        job_id,
        "title":         title,
        "org":           org,
        "sector":        sector,
        "required_techs":required_techs,
        "level":         level,
        "hr_email":      hr_email,
        "created_at":    datetime.utcnow().isoformat(),
        "candidates":    [],
        "total_invited": 0,
        "total_completed":0,
    }
    PIPELINES[job_id] = job
    return job


def get_job(job_id: str) -> Optional[dict]:
    return PIPELINES.get(job_id)


def add_candidate_to_pipeline(job_id: str, candidate: dict) -> dict:
    """
    Add a candidate profile to the job pipeline.
    candidate: {name, email, phone?, resume_text?, linkedin?, status}
    """
    job = PIPELINES.get(job_id)
    if not job:
        return {"error": "Job not found"}

    candidate_id = f"C{len(job['candidates'])+1:03d}"
    profile = {
        "candidate_id":   candidate_id,
        "name":           candidate.get("name", "Unknown"),
        "email":          candidate.get("email", ""),
        "phone":          candidate.get("phone", ""),
        "resume_text":    candidate.get("resume_text", ""),
        "linkedin":       candidate.get("linkedin", ""),
        "status":         "New",
        "session_id":     None,
        "overall_score":  0,
        "r1_score":       0,
        "r2_score":       0,
        "r3_score":       0,
        "integrity_score":0,
        "recommendation": "",
        "tech_match":     [],
        "tech_match_pct": 0,
        "behaviour_tags": [],
        "added_at":       datetime.utcnow().isoformat(),
        "completed_at":   None,
        "notes":          candidate.get("notes", ""),
        "hr_starred":     False,
    }
    # Auto-detect tech stack match
    profile["tech_match"], profile["tech_match_pct"] = _calculate_tech_match(
        candidate.get("resume_text", ""),
        job["required_techs"]
    )

    job["candidates"].append(profile)
    job["total_invited"] += 1
    return profile


def _calculate_tech_match(resume_text: str, required_techs: list) -> tuple:
    """Simple keyword match of required_techs against resume text."""
    if not resume_text or not required_techs:
        return [], 0
    resume_lower = resume_text.lower()
    matched = [t for t in required_techs if t.lower() in resume_lower]
    pct = round(len(matched) / len(required_techs) * 100) if required_techs else 0
    return matched, pct


def update_candidate_after_interview(job_id: str, candidate_id: str, session: dict) -> dict:
    """Sync interview results back into the pipeline profile."""
    job = PIPELINES.get(job_id)
    if not job:
        return {}

    for c in job["candidates"]:
        if c["candidate_id"] == candidate_id:
            c["session_id"]     = session.get("session_id")
            c["overall_score"]  = session.get("overall_score", 0)
            c["r1_score"]       = session.get("r1_score", 0)
            c["r2_score"]       = session.get("r2_score", 0)
            c["r3_score"]       = session.get("r3_score", 0)
            c["integrity_score"]= session.get("integrity_score", 0)
            c["recommendation"] = session.get("recommendation", "")
            c["behaviour_tags"] = session.get("all_behaviour_tags", [])[:6]
            c["status"]         = "Completed"
            c["completed_at"]   = datetime.utcnow().isoformat()
            job["total_completed"] += 1
            return c
    return {}


def update_candidate_status(job_id: str, candidate_id: str, new_status: str, notes: str = "") -> dict:
    """HR manually changes candidate status (Shortlisted / On Hold / Rejected)."""
    job = PIPELINES.get(job_id)
    if not job:
        return {}
    for c in job["candidates"]:
        if c["candidate_id"] == candidate_id:
            if new_status in PIPELINE_STATUSES:
                c["status"] = new_status
            if notes:
                c["notes"] = notes
            return c
    return {}


def toggle_star(job_id: str, candidate_id: str) -> dict:
    job = PIPELINES.get(job_id)
    if not job:
        return {}
    for c in job["candidates"]:
        if c["candidate_id"] == candidate_id:
            c["hr_starred"] = not c["hr_starred"]
            return c
    return {}


# ── Sorting / Filtering / Ranking ─────────────────────────

def get_ranked_candidates(job_id: str, sort_by: str = "overall_score",
                          status_filter: str = "all",
                          tech_filter: str = "all",
                          min_score: int = 0) -> list:
    """
    Return sorted & filtered candidate list.
    sort_by: overall_score | r2_score | tech_match_pct | integrity_score | name | added_at
    status_filter: all | Completed | Shortlisted | etc.
    tech_filter: tech name to filter by (must be in candidate's tech_match)
    min_score: minimum overall_score filter
    """
    job = PIPELINES.get(job_id)
    if not job:
        return []

    candidates = job["candidates"].copy()

    # Filter by status
    if status_filter != "all":
        candidates = [c for c in candidates if c["status"] == status_filter]

    # Filter by tech
    if tech_filter != "all":
        candidates = [c for c in candidates
                      if any(tech_filter.lower() in t.lower() for t in c.get("tech_match", []))]

    # Filter by min score
    candidates = [c for c in candidates if c["overall_score"] >= min_score]

    # Sort
    reverse = True
    if sort_by == "name":
        reverse = False
    elif sort_by == "added_at":
        reverse = False

    candidates.sort(key=lambda c: c.get(sort_by, 0) if sort_by != "name" else c.get("name", ""),
                    reverse=reverse)

    # Add rank
    for i, c in enumerate(candidates):
        c["rank"] = i + 1

    return candidates


def get_tech_stack_breakdown(job_id: str) -> dict:
    """
    Group completed candidates by their matched tech categories.
    Returns {category_name: [candidate_ids]}
    """
    job = PIPELINES.get(job_id)
    if not job:
        return {}

    breakdown = {cat: [] for cat in TECH_STACKS}
    breakdown["Other"] = []

    for c in job["candidates"]:
        if c["status"] not in ("Completed", "Shortlisted", "On Hold"):
            continue
        matched_cats = set()
        for tech in c.get("tech_match", []):
            for cat, techs in TECH_STACKS.items():
                if any(tech.lower() == t.lower() for t in techs):
                    matched_cats.add(cat)
        if matched_cats:
            for cat in matched_cats:
                breakdown[cat].append({
                    "candidate_id":  c["candidate_id"],
                    "name":          c["name"],
                    "overall_score": c["overall_score"],
                    "tech_match":    c["tech_match"],
                    "status":        c["status"],
                })
        else:
            breakdown["Other"].append({
                "candidate_id":  c["candidate_id"],
                "name":          c["name"],
                "overall_score": c["overall_score"],
                "status":        c["status"],
            })

    # Remove empty categories
    return {k: v for k, v in breakdown.items() if v}


def get_pipeline_summary(job_id: str) -> dict:
    """Return high-level pipeline stats for the HR dashboard."""
    job = PIPELINES.get(job_id)
    if not job:
        return {}

    candidates = job["candidates"]
    completed  = [c for c in candidates if c["status"] == "Completed"]
    shortlisted= [c for c in candidates if c["status"] == "Shortlisted"]
    rejected   = [c for c in candidates if c["status"] == "Rejected"]
    on_hold    = [c for c in candidates if c["status"] == "On Hold"]
    strong     = [c for c in completed if c["overall_score"] >= 78]

    avg_score = round(sum(c["overall_score"] for c in completed) / len(completed)) if completed else 0
    avg_tech  = round(sum(c["tech_match_pct"] for c in candidates) / len(candidates)) if candidates else 0

    top3 = sorted(completed, key=lambda c: c["overall_score"], reverse=True)[:3]

    return {
        "job_id":           job_id,
        "job_title":        job["title"],
        "org":              job["org"],
        "total_candidates": len(candidates),
        "total_invited":    job["total_invited"],
        "total_completed":  len(completed),
        "shortlisted":      len(shortlisted),
        "rejected":         len(rejected),
        "on_hold":          len(on_hold),
        "strongly_recommended": len(strong),
        "avg_score":        avg_score,
        "avg_tech_match":   avg_tech,
        "top_candidates":   [{"name": c["name"], "score": c["overall_score"], "rec": c["recommendation"]} for c in top3],
    }


def get_all_jobs() -> list:
    return [
        {
            "job_id":   j["job_id"],
            "title":    j["title"],
            "org":      j["org"],
            "total":    len(j["candidates"]),
            "completed":j["total_completed"],
        }
        for j in PIPELINES.values()
    ]
