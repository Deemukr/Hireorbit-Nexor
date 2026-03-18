"""routes/pipeline.py — Candidate Pipeline & HR Dashboard API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from agents.pipeline_agent import (
    create_job, get_job, add_candidate_to_pipeline,
    update_candidate_status, toggle_star,
    get_ranked_candidates, get_tech_stack_breakdown,
    get_pipeline_summary, get_all_jobs, PIPELINES
)

router = APIRouter()


class JobCreate(BaseModel):
    job_id: str
    title: str
    org: str
    sector: str = "IT"
    required_techs: List[str] = []
    level: str = "developer"
    hr_email: str = "hr@company.com"


class CandidateAdd(BaseModel):
    name: str
    email: str
    phone: str = ""
    resume_text: str = ""
    linkedin: str = ""
    notes: str = ""


class StatusUpdate(BaseModel):
    candidate_id: str
    new_status: str
    notes: str = ""


@router.post("/job/create")
async def create_pipeline_job(data: JobCreate):
    job = create_job(data.job_id, data.title, data.org, data.sector,
                     data.required_techs, data.level, data.hr_email)
    return {"success": True, "job": job}


@router.get("/job/{job_id}")
async def get_pipeline_job(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.get("/jobs")
async def list_jobs():
    return get_all_jobs()


@router.post("/job/{job_id}/candidates/add")
async def add_candidate(job_id: str, data: CandidateAdd):
    profile = add_candidate_to_pipeline(job_id, data.model_dump())
    if "error" in profile:
        raise HTTPException(404, profile["error"])
    return {"success": True, "candidate": profile}


@router.get("/job/{job_id}/candidates")
async def list_candidates(
    job_id: str,
    sort_by: str = "overall_score",
    status_filter: str = "all",
    tech_filter: str = "all",
    min_score: int = 0
):
    candidates = get_ranked_candidates(job_id, sort_by, status_filter, tech_filter, min_score)
    return {"job_id": job_id, "count": len(candidates), "candidates": candidates}


@router.get("/job/{job_id}/tech-breakdown")
async def tech_breakdown(job_id: str):
    return get_tech_stack_breakdown(job_id)


@router.get("/job/{job_id}/summary")
async def pipeline_summary(job_id: str):
    summary = get_pipeline_summary(job_id)
    if not summary:
        raise HTTPException(404, "Job not found")
    return summary


@router.post("/job/{job_id}/status")
async def update_status(job_id: str, data: StatusUpdate):
    result = update_candidate_status(job_id, data.candidate_id, data.new_status, data.notes)
    if not result:
        raise HTTPException(404, "Candidate not found")
    return {"success": True, "candidate": result}


@router.post("/job/{job_id}/star/{candidate_id}")
async def star_candidate(job_id: str, candidate_id: str):
    result = toggle_star(job_id, candidate_id)
    if not result:
        raise HTTPException(404, "Candidate not found")
    return {"success": True, "candidate": result}
