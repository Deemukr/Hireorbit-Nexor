"""
config.py — NexaHire v5 Global Configuration
=============================================
Nexora · NexaHire AI Talent Platform
"""
import os
from dotenv import load_dotenv
import anthropic

load_dotenv()

# ── Platform ──────────────────────────────────────────────────
PLATFORM_NAME  = "Nexora"
PLATFORM_BRAND = "NexaHire"
PLATFORM_EMAIL = "talent@nexora.ai"
PLATFORM_URL   = "https://nexora.ai"
VERSION        = "5.0.0"

# ── API Keys ──────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── Models ────────────────────────────────────────────────────
CLAUDE_MODEL  = "claude-sonnet-4-6"   # All evaluation — deep reasoning
CLAUDE_FAST   = "claude-haiku-4-5-20251001"  # Fast ops — integrity live checks, summaries

# ── Pass Gates ────────────────────────────────────────────────
R1_PASS_THRESHOLD = 60   # Screening: ≥60% to advance to R2
R2_PASS_THRESHOLD = 70   # Technical: ≥70% to advance to R3

# ── Score Weights ─────────────────────────────────────────────
R1_WEIGHT = 0.20   # Screening   — 20%
R2_WEIGHT = 0.45   # Technical   — 45% (primary signal)
R3_WEIGHT = 0.35   # Managerial  — 35%

# ── Recommendation Bands ──────────────────────────────────────
STRONGLY_RECOMMENDED = 78
CONDITIONAL_HIRE     = 65

# ── Integrity Thresholds ──────────────────────────────────────
INTEGRITY_CLEAR_THRESHOLD  = 70   # Score ≥70: Clear
INTEGRITY_REVIEW_THRESHOLD = 45   # Score 45–69: Review Recommended
# Score <45: High Risk — Manual Review Required

# ── Pipeline ──────────────────────────────────────────────────
PIPELINE_STATUSES = ["New", "Invited", "In Progress", "Completed", "Shortlisted", "On Hold", "Rejected"]

# ── Tech Stack Taxonomy ───────────────────────────────────────
TECH_STACKS = {
    "Frontend":       ["React", "Vue", "Angular", "Next.js", "TypeScript", "Tailwind CSS", "Svelte"],
    "Backend":        ["Node.js", "Python", "Java", "Go", "FastAPI", "Django", "Spring Boot", "Express"],
    "Database":       ["PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "DynamoDB", "Cassandra"],
    "Cloud & DevOps": ["AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "CI/CD", "Jenkins"],
    "Mobile":         ["React Native", "Flutter", "Swift", "Kotlin", "iOS", "Android"],
    "Data & AI":      ["Python", "TensorFlow", "PyTorch", "Pandas", "Spark", "SQL", "ML/AI", "LLMs"],
    "Security":       ["Penetration Testing", "SIEM", "IAM", "OWASP", "SOC", "Compliance"],
    "Clinical":       ["EMR/EHR", "HL7", "FHIR", "HIPAA", "Clinical Documentation", "Meditech"],
    "Finance":        ["Bloomberg", "Risk Modelling", "Basel III", "DCF", "VBA", "FRM/CFA"],
    "Legal":          ["Contract Drafting", "eDiscovery", "Relativity", "LexisNexis", "Compliance"],
    "Mainframe":      ["COBOL", "JCL", "DB2", "CICS", "VSAM", "IMS", "RACF", "z/OS"],
    "SAP":            ["SAP ABAP", "SAP Basis", "SAP S/4HANA", "SAP MM", "SAP SD", "SAP FI", "SAP BW"],
}

# ── Video (Jitsi — free, no account needed) ───────────────────
JITSI_BASE_URL = "https://meet.jit.si"


# ── Helpers ───────────────────────────────────────────────────

def get_anthropic_client() -> anthropic.Anthropic:
    """Return configured Anthropic client. Raises clear error if key missing."""
    if not ANTHROPIC_API_KEY:
        raise ValueError(
            "ANTHROPIC_API_KEY not set.\n"
            "1. Go to console.anthropic.com → API Keys\n"
            "2. Create a key\n"
            "3. In Replit: Secrets → add ANTHROPIC_API_KEY\n"
            "   OR locally: create .env file with ANTHROPIC_API_KEY=sk-ant-..."
        )
    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def get_recommendation(score: int) -> str:
    if score >= STRONGLY_RECOMMENDED:
        return "Strongly Recommended"
    elif score >= CONDITIONAL_HIRE:
        return "Conditional Hire"
    else:
        return "Not Recommended"


def get_integrity_flag(score: int) -> str:
    if score >= INTEGRITY_CLEAR_THRESHOLD:
        return "Clear"
    elif score >= INTEGRITY_REVIEW_THRESHOLD:
        return "Review Recommended"
    else:
        return "High Risk — Manual Review Required"
