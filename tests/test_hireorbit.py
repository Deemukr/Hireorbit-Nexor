"""
HireOrbit — Automated Test Suite
Run: cd hireorbit && python -m pytest tests/ -v
"""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# ── Agent Import Tests (no API key needed) ────────────────────────────────
def test_01_adaptive_question_engine_import():
    from agents.adaptive_question_engine import AdaptiveQuestionEngine
    a = AdaptiveQuestionEngine()
    assert a.health_check()["status"] == "healthy"

def test_02_anti_cheat_agent_import():
    from agents.anti_cheat_integrity import AntiCheatIntegrityAgent
    a = AntiCheatIntegrityAgent()
    assert a.health_check()["status"] == "healthy"

def test_03_behavioral_intelligence_import():
    from agents.behavioral_intelligence import BehavioralIntelligenceAgent
    a = BehavioralIntelligenceAgent()
    assert a.health_check()["status"] == "healthy"

def test_04_decision_agent_import():
    from agents.decision_agent import DecisionAgent
    a = DecisionAgent()
    assert a.health_check()["status"] == "healthy"

def test_05_mood_stress_import():
    from agents.mood_stress_detection import MoodStressDetectionAgent
    a = MoodStressDetectionAgent()
    assert a.health_check()["status"] == "healthy"

def test_06_multi_round_pipeline_import():
    from agents.multi_round_pipeline import MultiRoundPipelineAgent
    a = MultiRoundPipelineAgent()
    assert a.health_check()["status"] == "healthy"

def test_07_orchestrator_import():
    from agents.orchestrator import OrchestratorAgent
    a = OrchestratorAgent()
    assert a.health_check()["status"] == "healthy"

def test_08_rag_kb_import():
    from agents.rag_knowledge_base import RAGKnowledgeBaseAgent
    a = RAGKnowledgeBaseAgent()
    assert a.health_check()["status"] == "healthy"

def test_09_resume_intelligence_import():
    from agents.resume_intelligence import ResumeIntelligenceAgent
    a = ResumeIntelligenceAgent()
    assert a.health_check()["status"] == "healthy"

def test_10_scoring_engine_import():
    from agents.scoring_engine import ScoringEngine
    a = ScoringEngine()
    assert a.health_check()["status"] == "healthy"

def test_11_video_ai_agent_import():
    from agents.video_ai_agent import VideoAIAgent
    a = VideoAIAgent()
    assert a.health_check()["status"] == "healthy"

def test_12_voice_ai_agent_import():
    from agents.voice_ai_agent import VoiceAIAgent
    a = VoiceAIAgent()
    assert a.health_check()["status"] == "healthy"

def test_13_session_manager_import():
    from agents import session_manager
    assert hasattr(session_manager, "create_session")
    assert hasattr(session_manager, "get_session")
    assert hasattr(session_manager, "record_answer")

def test_14_pipeline_agent_import():
    from agents.pipeline_agent import create_job, add_candidate_to_pipeline, get_pipeline_summary
    assert callable(create_job)

# ── Logic Tests (no API key needed) ───────────────────────────────────────
def test_15_session_create():
    from agents.session_manager import create_session, get_session
    s = create_session({"org":"TestCo","role":"Engineer","level":"developer","sector":"IT","techs":["Python"],"hr_email":"hr@test.com","candidate_name":"Test Candidate"})
    assert s["session_id"].startswith("NH-")
    assert get_session(s["session_id"]) is not None

def test_16_scoring_engine_calculation():
    from agents.scoring_engine import ScoringEngine
    se = ScoringEngine()
    result = se.calculate_score({"technical_knowledge":85,"problem_solving":80,"communication":75,"behavioral_integrity":90,"cultural_fit":70,"experience_match":85})
    assert 0 <= result["overall_score"] <= 100
    assert result["verdict"] is not None

def test_17_decision_agent_hire():
    from agents.decision_agent import DecisionAgent
    da = DecisionAgent()
    result = da.decide({"overall_score":88,"verdict":"HIRE"}, integrity_score=85)
    assert "final_decision" in result

def test_18_decision_agent_disqualify_on_low_integrity():
    from agents.decision_agent import DecisionAgent
    da = DecisionAgent()
    result = da.decide({"overall_score":90,"verdict":"HIRE"}, integrity_score=30)
    assert "DISQUALIFIED" in result["final_decision"]

def test_19_anti_cheat_session():
    from agents.anti_cheat_integrity import AntiCheatIntegrityAgent
    a = AntiCheatIntegrityAgent()
    a.start_session("test-ac-001")
    result = a.record_event("test-ac-001", "tab_switch")
    assert result["event_recorded"] == "tab_switch"
    assert result["penalty_added"] == 30

def test_20_anti_cheat_auto_terminate():
    from agents.anti_cheat_integrity import AntiCheatIntegrityAgent
    a = AntiCheatIntegrityAgent()
    a.start_session("test-ac-002")
    for _ in range(3):
        a.record_event("test-ac-002", "devtools_open")   # 50pts each
    report = a.get_integrity_report("test-ac-002")
    assert report["session_status"] == "terminated"

def test_21_adaptive_difficulty_increases():
    from agents.adaptive_question_engine import AdaptiveQuestionEngine
    aqe = AdaptiveQuestionEngine()
    aqe.start_session("s1","Engineer","python","L2")
    aqe.record_answer_score("s1", 9)
    aqe.record_answer_score("s1", 9)
    state = aqe.session_state["s1"]
    assert state["difficulty"] in ["intermediate","senior","expert"]

def test_22_pipeline_create_and_add_candidate():
    from agents.pipeline_agent import create_job, add_candidate_to_pipeline, get_pipeline_summary
    create_job("JOB001","Python Dev","TestOrg","IT",["Python","FastAPI"],"developer","hr@test.com")
    c = add_candidate_to_pipeline("JOB001",{"name":"Alice","email":"alice@test.com","resume_text":"Python FastAPI Django"})
    assert c["candidate_id"] == "C001"
    assert "Python" in c["tech_match"]

def test_23_resume_intelligence_parse():
    from agents.resume_intelligence import ResumeIntelligenceAgent
    ri = ResumeIntelligenceAgent()
    result = ri.parse_resume("5 years experience with Python FastAPI PostgreSQL AWS Docker Kubernetes")
    assert result["experience_years"] == 5
    assert len(result["skills"]) > 0

def test_24_multi_round_pipeline_l1_to_l2():
    from agents.multi_round_pipeline import MultiRoundPipelineAgent
    mp = MultiRoundPipelineAgent()
    mp.create_pipeline("C999","JOB001","Engineer")
    result = mp.complete_round("C999", round_score=75.0)
    assert result["outcome"] == "ADVANCE"
    assert result["next_round"] == "L2"

def test_25_multi_round_bypass_l3():
    from agents.multi_round_pipeline import MultiRoundPipelineAgent
    mp = MultiRoundPipelineAgent()
    mp.create_pipeline("C998","JOB001","Engineer")
    mp.complete_round("C998", round_score=75.0)   # L1 pass
    result = mp.complete_round("C998", round_score=92.0)  # L2 exceptional
    assert result["outcome"] == "BYPASS_L3"

def test_26_video_agent_multiple_faces():
    from agents.video_ai_agent import VideoAIAgent
    va = VideoAIAgent()
    va.start_session("vid-001")
    result = va.process_frame("vid-001", {"faces_detected":2,"gaze":"screen","expression":"neutral","lighting":"good"})
    assert any("INTEGRITY VIOLATION" in a for a in result["alerts"])

def test_27_mood_stress_detection():
    from agents.mood_stress_detection import MoodStressDetectionAgent
    msd = MoodStressDetectionAgent()
    result = msd.detect(
        {"avg_filler_words_per_answer":5,"avg_speaking_pace_wpm":220},
        {"screen_gaze_pct":40}
    )
    assert result["stress_level"] in ["LOW","MODERATE","HIGH"]

def test_28_rag_retrieve():
    from agents.rag_knowledge_base import RAGKnowledgeBaseAgent
    rag = RAGKnowledgeBaseAgent()
    result = rag.retrieve("python GIL", "session-x")
    assert isinstance(result["results"], list)

def test_29_scoring_engine_zero_safe():
    from agents.scoring_engine import ScoringEngine
    se = ScoringEngine()
    result = se.calculate_score({})
    assert result["overall_score"] == 0.0

def test_30_session_complete_round():
    from agents.session_manager import create_session, complete_round, get_session
    s = create_session({"org":"Co","role":"Dev","level":"developer","sector":"IT","techs":[],"hr_email":"hr@co.com","candidate_name":"Bob"})
    sid = s["session_id"]
    complete_round(sid, 1, 72)
    updated = get_session(sid)
    assert updated["r1_score"] == 72
    assert updated["r1_passed"] == True

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
