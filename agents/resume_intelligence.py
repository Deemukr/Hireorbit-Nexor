"""
HireOrbit — Resume Intelligence Agent (Agent 2)
Parses JD + resume, extracts skills, experience, gaps.
"""
import re
import json
from typing import Dict, List, Any

class ResumeIntelligenceAgent:
    """Parses resumes and job descriptions, extracts structured data."""

    SKILL_PATTERNS = {
        "languages": ["python","java","javascript","typescript","go","rust","c++","c#","kotlin","swift","ruby","php","scala"],
        "frameworks": ["react","angular","vue","django","fastapi","spring","nodejs","flutter","nextjs","express"],
        "cloud": ["aws","azure","gcp","kubernetes","docker","terraform","ansible","jenkins"],
        "databases": ["postgresql","mysql","mongodb","redis","elasticsearch","cassandra","dynamodb","supabase"],
        "ai_ml": ["pytorch","tensorflow","langchain","openai","huggingface","sklearn","pandas","numpy"],
    }

    def parse_resume(self, text: str) -> Dict:
        text_lower = text.lower()
        extracted_skills = {}
        for category, skills in self.SKILL_PATTERNS.items():
            found = [s for s in skills if s in text_lower]
            if found:
                extracted_skills[category] = found
        exp_years = self._extract_experience_years(text)
        education = self._extract_education(text_lower)
        return {
            "skills": extracted_skills,
            "total_skills": sum(len(v) for v in extracted_skills.values()),
            "experience_years": exp_years,
            "education": education,
            "raw_length": len(text),
        }

    def parse_jd(self, jd_text: str) -> Dict:
        jd_lower = jd_text.lower()
        required_skills = {}
        for category, skills in self.SKILL_PATTERNS.items():
            found = [s for s in skills if s in jd_lower]
            if found:
                required_skills[category] = found
        exp_match = re.search(r"(\d+)\+?\s*years?\s*(?:of\s*)?experience", jd_lower)
        min_exp = int(exp_match.group(1)) if exp_match else 0
        return {"required_skills": required_skills, "min_experience_years": min_exp}

    def match_resume_to_jd(self, resume_text: str, jd_text: str) -> Dict:
        resume_data = self.parse_resume(resume_text)
        jd_data = self.parse_jd(jd_text)
        resume_flat = [s for skills in resume_data["skills"].values() for s in skills]
        jd_flat = [s for skills in jd_data["required_skills"].values() for s in skills]
        matched = [s for s in jd_flat if s in resume_flat]
        missing = [s for s in jd_flat if s not in resume_flat]
        match_pct = round(len(matched) / max(len(jd_flat), 1) * 100, 1)
        exp_ok = resume_data["experience_years"] >= jd_data["min_experience_years"]
        return {
            "match_percentage": match_pct,
            "matched_skills": matched,
            "missing_skills": missing,
            "experience_match": exp_ok,
            "candidate_exp_years": resume_data["experience_years"],
            "required_exp_years": jd_data["min_experience_years"],
            "recommendation": "PROCEED" if match_pct >= 60 and exp_ok else "REVIEW" if match_pct >= 40 else "REJECT",
        }

    def _extract_experience_years(self, text: str) -> int:
        patterns = [r"(\d+)\+?\s*years?\s*(?:of\s*)?(?:work\s*)?experience", r"experience[:\s]+(\d+)\+?\s*years?"]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        return 0

    def _extract_education(self, text: str) -> List[str]:
        degrees = []
        for deg in ["phd","ph.d","m.tech","mtech","mba","m.e.","b.tech","btech","b.e.","be","msc","bsc"]:
            if deg in text:
                degrees.append(deg.upper())
        return degrees

    def health_check(self) -> Dict:
        return {"agent": "ResumeIntelligenceAgent", "status": "healthy", "skill_categories": list(self.SKILL_PATTERNS.keys())}
