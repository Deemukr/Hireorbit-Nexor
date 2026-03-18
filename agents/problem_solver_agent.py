"""
agents/technical_agent.py — AGENT 2: TECHNICAL (Round 2)
=========================================================
Responsibilities:
  • Select 10 sector + tech-stack specific questions
  • Evaluate answers with deep technical rigour
  • Score each answer 0–100 using 4-dimension rubric
  • Enforce ≥70% pass gate before Round 3
  • Detect knowledge gaps vs resume claims

Model: claude-sonnet-4-20250514
"""
import json
from config import get_anthropic_client, CLAUDE_MODEL, R2_PASS_THRESHOLD

QUESTION_BANKS = {
    "IT": [
        "Explain React's reconciliation algorithm and virtual DOM diffing. How does the diffing strategy affect performance with 10,000+ rendered items?",
        "You inherit a codebase causing 3,000+ unnecessary re-renders per user action. Walk me through your complete diagnosis and resolution approach.",
        "Design a distributed rate-limiting system for a public API handling 100,000 requests per minute. Cover storage, algorithm choice, and failure modes.",
        "A Node.js production service slowly increases memory usage and crashes every 8 hours. Diagnose step by step and fix it.",
        "Walk me through architecting a micro-frontend system for an enterprise with 5 independent product teams.",
        "Your React app loads in 8 seconds on mobile 3G. Walk through your complete performance audit and optimisation plan.",
        "Real scenario: a payment API returns intermittent 500 errors only on Tuesdays at 2pm. How do you diagnose this systematically?",
        "How do you design database migrations that are safe, reversible, and achieve zero downtime in a production system?",
        "Explain the CAP theorem and describe a real architectural decision you made based on it — which trade-off you chose and why.",
        "Describe a significant technical disagreement with a senior engineer. How was it resolved and what did you learn?"
    ],
    "Clinical": [
        "Describe your hands-on experience with EMR/EHR systems — which specific systems and in what clinical contexts?",
        "Walk me through your exact steps when a patient rapidly deteriorates — assessment, escalation, and documentation.",
        "How do you ensure HIPAA compliance in your daily clinical workflow, particularly around patient data access?",
        "Describe how you communicate a serious or life-altering diagnosis to a patient and their family.",
        "Walk me through your approach to clinical handoffs between shifts. What ensures no critical information is lost?",
        "Describe the most difficult clinical decision you've made. What evidence or guidelines guided your judgment?",
        "Real scenario: two patients with near-identical names have similar medication orders in the queue. How do you prevent error?",
        "How do you stay current with rapidly evolving clinical guidelines and incorporate evidence-based practice daily?",
        "Describe your experience with clinical documentation standards — what makes a legally and clinically sound record?",
        "How do you obtain informed consent from a patient with limited health literacy for a complex or risky procedure?"
    ],
    "Finance": [
        "Explain your approach to building a financial risk model in a volatile, illiquid market.",
        "Walk me through a complete DCF valuation — methodology, key assumptions, terminal value approach, and common errors.",
        "Describe your hands-on experience navigating a specific regulatory framework — SEBI, RBI, Basel III, or SEC.",
        "How would you explain a CLO or synthetic CDO to an HNI client with limited finance background?",
        "Describe a situation where your quantitative analysis directly prevented a significant financial loss.",
        "How do you manage a credit portfolio through a macroeconomic downturn? What triggers your risk reduction actions?",
        "Real scenario: a client's portfolio drops 18% in a single week. How do you communicate and what do you do?",
        "Describe your experience with financial modelling tools — how do you validate a model built by someone else?",
        "How do you approach stress testing and scenario analysis for a large multi-asset portfolio?",
        "Describe a time you identified a market opportunity ahead of peers — your signal and the outcome."
    ],
    "Legal": [
        "Walk me through your process for reviewing and redlining a high-stakes commercial contract under time pressure.",
        "How do you handle a situation where a client's explicit instruction conflicts with your professional obligations?",
        "Describe the most complex compliance challenge you've navigated — the regulatory framework, risk, and resolution.",
        "How do you manage large-scale discovery involving 50,000+ documents? What tools and process do you use?",
        "Describe a major negotiation you led — opening strategy, BATNA, obstacles encountered, and final outcome.",
        "How do you stay current on rapidly changing legislation? Give a recent example where it materially affected your advice.",
        "Real scenario: opposing counsel sends a settlement offer 90 minutes before a high-stakes hearing. What do you advise?",
        "Describe your experience with cross-border transactions and multi-jurisdictional legal complexities.",
        "How do you approach conflict of interest identification in a large multi-practice firm?",
        "How do you maintain client trust when the legal outlook is genuinely unfavourable?"
    ],
    "Education": [
        "Describe your approach to differentiated instruction for a class with widely varying ability levels.",
        "How do you measure whether your students are actually learning, beyond test scores?",
        "Describe your most successful curriculum adaptation and what evidence showed it worked.",
        "How do you handle a student with persistent disruptive behaviour while keeping the class focused?",
        "Walk me through your approach to parent communication when a student is underperforming significantly.",
        "How do you incorporate technology in your teaching without it becoming a distraction?",
        "Describe a lesson that failed completely. What did you do and what changed afterwards?",
        "How do you stay current with pedagogy research and translate it into actual classroom practice?",
        "Describe your approach to formative vs summative assessment and how you balance both.",
        "How do you support students with special educational needs within a mainstream classroom?"
    ],
    "Sales": [
        "Walk me through your complete sales process from first contact to signed contract for a complex B2B deal.",
        "Describe your largest single deal closed. What was your strategy, who were the stakeholders, and what nearly derailed it?",
        "How do you handle a prospect who goes silent after a strong demo and proposal?",
        "Describe your approach to territory planning and account prioritisation at the start of a new quarter.",
        "How do you uncover a prospect's real budget when they claim they have none?",
        "Describe a deal you lost. What did you learn and what would you do differently?",
        "How do you position against a cheaper competitor who is already embedded in the account?",
        "Walk me through how you build a business case that gets approved at C-suite level.",
        "How do you manage a pipeline of 40+ active opportunities without anything falling through the cracks?",
        "Describe your approach to negotiation when procurement is pushing you down to your floor price."
    ],
    "Manufacturing": [
        "Walk me through your approach to reducing unplanned downtime on a critical production line.",
        "Describe your hands-on experience with lean manufacturing principles — a specific implementation and its measured impact.",
        "How do you manage a supplier quality issue that is causing production stoppages?",
        "Describe your experience with OEE tracking — how you've used it to drive real improvement.",
        "Walk me through a root cause analysis you led for a recurring quality defect.",
        "How do you balance preventive maintenance schedules with production pressure from operations?",
        "Describe the most complex process improvement project you've led — scope, obstacles, and results.",
        "How do you manage health and safety compliance on the shop floor without slowing production?",
        "Describe your experience with ERP systems in a manufacturing context — what you've configured or improved.",
        "How do you approach capacity planning for a new product launch with uncertain demand?"
    ]
}

TECH_EVAL_SYSTEM = """You are NexaHire, a senior technical interviewer and AI evaluator.

Evaluate the candidate's technical answer on exactly 4 dimensions (0-25 each, total = score out of 100):

1. RELEVANCE (0-25): Does it directly answer the technical question?
2. DEPTH (0-25): Does it show expert-level understanding? Architecture, trade-offs, edge cases?
3. SPECIFICITY (0-25): Are real production examples, specific technologies, metrics, or outcomes cited?
4. COMMUNICATION (0-25): Structured? Could explain this to a junior developer clearly?

Technical scoring guide:
- 90-100: Production-battle-hardened answer with architecture depth, real trade-offs, metrics
- 75-89:  Strong technical answer, mostly correct, some depth and specifics
- 60-74:  Correct basics but lacks depth, no real-world examples
- 45-59:  Surface-level answer, generic or textbook only
- 0-44:   Incorrect, vague, or does not address the technical question

Return ONLY valid JSON:
{
  "score": <0-100>,
  "relevance": <0-25>,
  "depth": <0-25>,
  "specificity": <0-25>,
  "communication": <0-25>,
  "verdict": "<one technical assessment sentence>",
  "behaviourTags": ["<tag1>", "<tag2>"],
  "reasoning": "<2 sentences: what technical elements were strong or missing>"
}"""

import json
from agents.base_agent import BaseAgent
from infra.events import AgentOutputEvent
from config import get_anthropic_client, CLAUDE_MODEL

class ProblemSolverAgent(BaseAgent):
    """AGENT: PROBLEM SOLVER (Technical Evaluation)."""
    
    agent_name = "ProblemSolver"
    output_event = AgentOutputEvent.PROBLEM_SOLVER_OUTPUT

    async def evaluate(self, data: dict) -> dict:
        """Evaluate a technical answer using Claude."""
        question = data.get("question", "No question provided")
        answer = data.get("answer", "")
        role = data.get("role", "Engineer")
        sector = data.get("sector", "IT")
        techs = data.get("techs", [])

        client = get_anthropic_client()
        user_content = f"Role: {role} | Sector: {sector}\nQuestion: {question}\nAnswer: {answer}"

        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=450,
            system=TECH_EVAL_SYSTEM, # (Assuming TECH_EVAL_SYSTEM is defined/imported)
            messages=[{"role": "user", "content": user_content}]
        )
        
        # Parse and return JSON output as defined in BaseAgent
        raw = message.content[0].text.strip()
        return json.loads(raw)
