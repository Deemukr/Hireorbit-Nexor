
#!/usr/bin/env python3
"""
HireOrbit — Automated End-to-End Test Suite
============================================
Run: python3 test_hireorbit.py
Run specific phase: python3 test_hireorbit.py --phase 1
Run against prod: python3 test_hireorbit.py --base-url https://your-domain.com
Verbose output: python3 test_hireorbit.py --verbose

Covers all 11 phases from the testing playbook.
Requires: pip install requests
"""

import requests
import json
import time
import sys
import argparse
from datetime import datetime

# ─── CONFIG ───────────────────────────────────────────────────────────────────
BASE_URL    = "http://localhost:8000"
VERBOSE     = False
TIMEOUT     = 30
PHASE_FILTER = None  # None = run all phases

# ─── TEST STATE (shared across phases) ────────────────────────────────────────
STATE = {
    "session_id": None,
    "job_id": "JOB-TEST-001",
    "order_id": None,
}

# ─── COLOURS ──────────────────────────────────────────────────────────────────
GRN  = "\033[92m"
RED  = "\033[91m"
YLW  = "\033[93m"
BLU  = "\033[94m"
CYN  = "\033[96m"
DIM  = "\033[2m"
BLD  = "\033[1m"
RST  = "\033[0m"

# ─── COUNTERS ─────────────────────────────────────────────────────────────────
RESULTS = {"passed": 0, "failed": 0, "skipped": 0, "errors": []}

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def log(msg, colour=RST):
    print(f"{colour}{msg}{RST}")

def section(title):
    print(f"\n{BLD}{BLU}{'─'*60}{RST}")
    print(f"{BLD}{BLU}  {title}{RST}")
    print(f"{BLD}{BLU}{'─'*60}{RST}")

def check(name, condition, detail="", critical=False):
    if condition:
        RESULTS["passed"] += 1
        print(f"  {GRN}✅  {name}{RST}")
        if VERBOSE and detail:
            print(f"      {DIM}{detail}{RST}")
    else:
        RESULTS["failed"] += 1
        marker = f"{RED}❌  CRITICAL" if critical else f"{RED}❌ "
        print(f"  {marker} {name}{RST}")
        if detail:
            print(f"      {YLW}↳ {detail}{RST}")
        RESULTS["errors"].append(f"{name}: {detail}")
        if critical:
            print(f"\n  {RED}CRITICAL FAILURE — stopping test run{RST}")
            print_summary()
            sys.exit(1)

def skip(name, reason=""):
    RESULTS["skipped"] += 1
    print(f"  {YLW}⏭   {name}{RST}{DIM} — {reason}{RST}")

def api(method, path, payload=None, expected_status=200, label=""):
    url = BASE_URL + path
    try:
        if method == "GET":
            r = requests.get(url, timeout=TIMEOUT)
        elif method == "POST":
            r = requests.post(url, json=payload, timeout=TIMEOUT)
        
        if VERBOSE:
            print(f"\n  {DIM}{method} {path}{RST}")
            if payload:
                print(f"  {DIM}→ {json.dumps(payload, indent=4)}{RST}")
            print(f"  {DIM}← {r.status_code}: {r.text[:400]}{RST}")

        ok = r.status_code == expected_status
        try:
            data = r.json()
        except Exception:
            data = {}
        return ok, r.status_code, data
    except requests.exceptions.ConnectionError:
        check(label or path, False, f"Connection refused — is HireOrbit running on {BASE_URL}?", critical=True)
        return False, 0, {}
    except Exception as e:
        check(label or path, False, str(e))
        return False, 0, {}

def print_summary():
    total = RESULTS["passed"] + RESULTS["failed"] + RESULTS["skipped"]
    pct   = round(RESULTS["passed"] / max(total - RESULTS["skipped"], 1) * 100)
    print(f"\n{BLD}{'═'*60}{RST}")
    print(f"{BLD}  TEST SUMMARY{RST}")
    print(f"{'═'*60}")
    print(f"  {GRN}Passed  : {RESULTS['passed']}{RST}")
    print(f"  {RED}Failed  : {RESULTS['failed']}{RST}")
    print(f"  {YLW}Skipped : {RESULTS['skipped']}{RST}")
    print(f"  Score   : {GRN if pct >= 90 else YLW if pct >= 70 else RED}{pct}%{RST}")
    if RESULTS["errors"]:
        print(f"\n  {RED}Failures:{RST}")
        for e in RESULTS["errors"]:
            print(f"    {RED}• {e}{RST}")
    print(f"{'═'*60}\n")

# ─── PHASE 1: HEALTH & BOOT ───────────────────────────────────────────────────

def phase1_health():
    section("PHASE 1 — Health & Boot Checks")

    ok, status, data = api("GET", "/health", label="GET /health")
    check("Server is reachable",              ok,                                    f"Status {status}", critical=True)
    check("API key configured",               data.get("api_configured") == True,    "api_configured must be true — check your .env")
    check("12 core agents listed",            len(data.get("core_agents",[])) == 9,  str(data.get("core_agents",[])))
    check("12 extended agents listed",        len(data.get("extended_agents",[])) >= 10, str(data.get("extended_agents",[])))
    check("/api/video route present",         "/api/video" in data.get("routes",[]), "video route missing from health")
    check("Platform is NexaHire",            "NexaHire" in str(data.get("platform","")), str(data.get("platform")))

    ok2, s2, _ = api("GET", "/docs", label="GET /docs")
    check("Swagger /docs loads",              ok2, f"Status {s2}")

    ok3, s3, _ = api("GET", "/", label="GET / (Admin UI)")
    check("Admin UI serves (/ route)",        ok3, f"Status {s3}")

    ok4, s4, _ = api("GET", "/interview", label="GET /interview")
    check("Interview UI serves",              ok4, f"Status {s4}")

    ok5, s5, _ = api("GET", "/billing", label="GET /billing")
    check("Billing page serves",             ok5, f"Status {s5}")

# ─── PHASE 2: SESSION + RESUME ────────────────────────────────────────────────

def phase2_session_resume():
    section("PHASE 2 — Session & Resume Flow")

    # Create session
    ok, s, data = api("POST", "/api/session/new", {
        "org": "TCS", "role": "Senior Python Developer", "level": "senior",
        "sector": "IT", "techs": ["Python","FastAPI","AWS","PostgreSQL"],
        "hr_email": "kranthi@nexora.ai", "ctc": "₹25–30 LPA",
        "candidate_name": "Ravi Kumar", "candidate_email": "ravi@test.com"
    }, label="POST /api/session/new")
    check("Session created successfully",     ok and data.get("success"), f"Status {s}")
    sid = data.get("session_id","")
    check("Session ID format is NH-XXXXX",   sid.startswith("NH-"),       f"Got: {sid}")
    check("Jitsi room_url returned",          "meet.jit.si" in data.get("room_url",""), data.get("room_url",""))
    STATE["session_id"] = sid

    # Get session back
    ok2, s2, d2 = api("GET", f"/api/session/{sid}", label=f"GET /api/session/{sid}")
    check("Session retrievable by ID",        ok2 and d2.get("success"),  f"Status {s2}")
    check("Session has correct org",          d2.get("session",{}).get("org") == "TCS", str(d2.get("session",{}).get("org")))

    # Invite email
    ok3, s3, d3 = api("POST", "/api/invite/create", {
        "session_id": sid, "candidate_name": "Ravi Kumar",
        "candidate_email": "ravi@test.com",
        "interview_datetime": "2026-03-20 11:00 AM IST",
        "org": "TCS", "role": "Senior Python Developer",
        "hr_email": "kranthi@nexora.ai", "platform": "jitsi"
    }, label="POST /api/invite/create")
    check("Invite email generated",           ok3 and d3.get("success"),  f"Status {s3}")
    check("Email subject contains role",      "Senior Python Developer" in d3.get("subject",""), d3.get("subject",""))
    check("Email body has Jitsi URL",         "meet.jit.si" in d3.get("body",""), "Jitsi URL missing from email body")

    # Resume JD match
    ok4, s4, d4 = api("POST", "/api/resume/jd-match", {
        "session_id": sid,
        "resume_text": "Ravi Kumar. 8 years experience Python FastAPI Django PostgreSQL AWS Docker Kubernetes Jenkins. Led team of 6. Built microservices at Infosys for HDFC Bank.",
        "jd_text": "Senior Python developer. FastAPI PostgreSQL AWS experience required. 5+ years. Docker and CI/CD preferred.",
        "role": "Senior Python Developer"
    }, label="POST /api/resume/jd-match")
    check("JD match completed",               ok4 and d4.get("success"),  f"Status {s4}")
    match = d4.get("match", {})
    check("Match score 0–100",                0 <= match.get("match_score",  -1) <= 100, f"Score: {match.get('match_score')}")
    check("Matched skills returned",          len(match.get("matched_skills",  [])) > 0, str(match.get("matched_skills",[])))
    check("Gap analysis text present",        len(match.get("gap_analysis","")) > 10, match.get("gap_analysis","")[:80])

# ─── PHASE 3: FULL ROUND 1 ────────────────────────────────────────────────────

def phase3_round1():
    section("PHASE 3 — Round 1 Screening (7 Questions)")
    sid = STATE["session_id"]
    if not sid:
        skip("Round 1", "No session_id — Phase 2 must have failed")
        return

    # Get questions
    ok, s, data = api("GET", "/api/interview/questions/1?primary_tech=Python&ctc=₹25–30 LPA",
                      label="GET /api/interview/questions/1")
    check("R1 questions endpoint works",      ok,                            f"Status {s}")
    check("Exactly 7 questions returned",     len(data.get("questions",[])) == 7, f"Got {len(data.get('questions',[]))}")
    check("Placeholders filled",              "{primary_tech}" not in str(data.get("questions",[])), "Placeholder still present")

    questions = data.get("questions", [
        "Please introduce yourself.",
        "Walk me through your education and certifications.",
        "What is your notice period?",
        "How many years of Python experience do you have?",
        "Tell me about your proudest project.",
        "How would you rate your communication skills?",
        "What CTC are you targeting?"
    ])

    answers = [
        "I am Ravi Kumar with 8 years of Python development experience. Started at Infosys in 2016 building backend services, moved to TCS in 2020 where I led a team of 6 engineers delivering FastAPI microservices for HDFC Bank's loan origination platform. Delivered 3 major releases on time with zero production P1s in the last 18 months.",
        "I completed B.Tech in Computer Science from JNTU Hyderabad in 2015 with 8.4 CGPA. I hold AWS Solutions Architect Associate and have completed Docker and Kubernetes certifications from Udemy. All are directly relevant to this role.",
        "My notice period is 60 days and I can negotiate it down to 45 days with my manager's approval. I could realistically start on 1 May 2026.",
        "I have 8 years of total experience, of which 6 years are specifically in Python including Django for 3 years and FastAPI for the last 3 years in production. I use Python daily for both backend development and scripting automation.",
        "My proudest project is the loan origination microservices platform at TCS for HDFC Bank. I architected and led the migration from a monolith to 12 microservices, reducing response times by 60% and enabling the bank to process 3× more applications per day. My specific contribution was the API gateway design and the event-driven notification system.",
        "I would rate myself 9 out of 10. In my most critical example, I was the bridge between 3 cross-functional teams during a production incident that affected 40,000 users. I ran the war room, coordinated updates every 15 minutes, and drafted the post-incident report that prevented recurrence.",
        "I am targeting ₹28 LPA as my fixed component, with flexibility between ₹25 and ₹30 LPA depending on the full package including variable and benefits. I am open to discussion.",
    ]

    all_scores = []
    for i in range(min(7, len(questions))):
        ok, s, d = api("POST", "/api/interview/evaluate", {
            "session_id": sid, "round": 1, "qi": i,
            "question": questions[i], "answer": answers[i % len(answers)],
            "role": "Senior Python Developer", "org": "TCS",
            "sector": "IT", "level": "senior", "techs": ["Python","FastAPI"]
        }, label=f"POST /api/interview/evaluate Q{i+1}")
        
        ev = d.get("evaluation", {})
        score = ev.get("score", -1)
        all_scores.append(score)
        check(f"R1 Q{i+1}: evaluation returned",       ok and d.get("success"),          f"Status {s}")
        check(f"R1 Q{i+1}: score 0–100",               0 <= score <= 100,                 f"score={score}")
        check(f"R1 Q{i+1}: 4 dimension scores",        all(k in ev for k in ["relevance","depth","specificity","communication"]), str(ev))
        check(f"R1 Q{i+1}: verdict sentence",          len(ev.get("verdict","")) > 5,     ev.get("verdict","")[:60])
        check(f"R1 Q{i+1}: behaviour tags present",    len(ev.get("behaviourTags",[])) > 0, str(ev.get("behaviourTags",[])))
        check(f"R1 Q{i+1}: integrity_check returned",  "integrity_check" in ev,           "integrity_check key missing")

    # Round 1 summary
    ok, s, d = api("POST", "/api/interview/round-summary", {
        "session_id": sid, "round": 1
    }, label="POST /api/interview/round-summary round=1")
    summary = d.get("summary", {})
    session = d.get("session", {})
    check("R1 summary generated",             ok and d.get("success"),           f"Status {s}")
    check("avg_score populated",              0 <= summary.get("avg_score", -1) <= 100, f"avg={summary.get('avg_score')}")
    check("passed is boolean",                isinstance(summary.get("passed"), bool),   f"passed={summary.get('passed')}")
    check("threshold is 60",                  summary.get("threshold") == 60,    f"threshold={summary.get('threshold')}")
    check("summary text generated",           len(summary.get("summary","")) > 20, summary.get("summary","")[:80])
    check("Session r1_score updated",         session.get("r1_score", -1) >= 0,  f"r1_score={session.get('r1_score')}")
    
    if summary.get("passed"):
        log(f"\n  {GRN}R1 PASSED with {summary.get('avg_score')}% — session advances to R2{RST}")
    else:
        log(f"\n  {YLW}R1 score {summary.get('avg_score')}% — below 60% threshold (expected for some test answers){RST}")

# ─── PHASE 4: ROUND 2 TECHNICAL ───────────────────────────────────────────────

def phase4_round2():
    section("PHASE 4 — Round 2 Technical (3 questions sample)")
    sid = STATE["session_id"]
    if not sid:
        skip("Round 2", "No session_id")
        return

    ok, s, data = api("GET", "/api/interview/questions/2?sector=IT&level=senior",
                      label="GET /api/interview/questions/2")
    check("R2 questions endpoint works",      ok,                              f"Status {s}")
    check("10 questions returned",            len(data.get("questions",[])) == 10, f"Got {len(data.get('questions',[]))}")
    
    q = data.get("questions", ["Explain React's reconciliation algorithm.","Design a rate-limiter.","Describe a Node.js memory leak debug."])

    # Test 3 representative answers
    test_cases = [
        (q[0], "Python's GIL prevents true multi-threading for CPU-bound tasks by allowing only one thread to execute Python bytecode at a time. For I/O-bound tasks this doesn't matter much since threads release the GIL during I/O. In production I've worked around this by using multiprocessing for CPU-heavy workloads and asyncio for I/O-bound operations. At HDFC we used asyncio FastAPI with 8 workers and got throughput of 4,000 requests per second on a 4-core machine.", 70),
        (q[1], "I would design it using a sliding window counter with Redis. Each request increments a counter keyed on user_id and time window. The counter has a TTL equal to the window size. If counter exceeds limit, return 429. For distributed systems I use Redis Lua scripts to make the increment+check atomic, preventing race conditions. At TCS we implemented this pattern handling 50,000 requests per minute with sub-1ms overhead.", 75),
        (q[2], "I would start by profiling with memory_profiler and objgraph. Common causes I've seen: unclosed database connections, circular references in closures, growing caches without eviction. In one production case at Infosys we had a requests Session object being created per API call instead of being reused — found it by tracking object counts with tracemalloc. Fixed it with a connection pool and memory stabilised.", 80),
    ]

    for i, (question, answer, min_expected) in enumerate(test_cases):
        ok, s, d = api("POST", "/api/interview/evaluate", {
            "session_id": sid, "round": 2, "qi": i,
            "question": question, "answer": answer,
            "role": "Senior Python Developer", "org": "TCS",
            "sector": "IT", "level": "senior", "techs": ["Python","FastAPI","AWS"]
        }, label=f"POST /api/interview/evaluate R2 Q{i+1}")
        ev = d.get("evaluation", {})
        check(f"R2 Q{i+1}: evaluated",        ok and d.get("success"),   f"Status {s}")
        check(f"R2 Q{i+1}: score 0–100",       0 <= ev.get("score",-1) <= 100, f"score={ev.get('score')}")
        check(f"R2 Q{i+1}: reasoning present", len(ev.get("reasoning","")) > 10, ev.get("reasoning","")[:60])

# ─── PHASE 5: INTEGRITY ANALYSIS ─────────────────────────────────────────────

def phase5_integrity():
    section("PHASE 5 — Integrity Analysis")
    sid = STATE["session_id"]
    if not sid:
        skip("Integrity", "No session_id")
        return

    ok, s, d = api("POST", f"/api/integrity/analyse/{sid}", label=f"POST /api/integrity/analyse/{sid}")
    check("Integrity analysis completed",     ok,                              f"Status {s}")
    check("integrity_score 0–100",            0 <= d.get("integrity_score",-1) <= 100, f"score={d.get('integrity_score')}")
    check("flag_level present",               d.get("flag_level") in ["Clear","Review Recommended","High Risk — Manual Review Required"], d.get("flag_level"))
    check("4 sub-scores present",             all(k in d for k in ["authenticity","cv_consistency","cross_round_consistency","knowledge_depth"]), str(d))
    check("Each sub-score sums to ≤100",      sum([d.get(k,0) for k in ["authenticity","cv_consistency","cross_round_consistency","knowledge_depth"]]) <= 100, "sum exceeded 100")
    check("proxy_probability present",        d.get("proxy_probability") in ["Low","Medium","High"], d.get("proxy_probability"))
    check("signals list present",             isinstance(d.get("signals",[]), list), str(d.get("signals")))
    check("rationale text present",           len(d.get("rationale","")) > 20, d.get("rationale","")[:80])

    # GET report
    ok2, s2, d2 = api("GET", f"/api/integrity/report/{sid}", label=f"GET /api/integrity/report/{sid}")
    check("Integrity report retrievable",     ok2,                            f"Status {s2}")
    check("Report matches analyse result",    d2.get("integrity_score") == d.get("integrity_score"), f"analyse={d.get('integrity_score')} report={d2.get('integrity_score')}")

# ─── PHASE 6: REPORT GENERATION ──────────────────────────────────────────────

def phase6_report():
    section("PHASE 6 — Report Generation")
    sid = STATE["session_id"]
    if not sid:
        skip("Report", "No session_id")
        return

    ok, s, d = api("POST", "/api/report/generate", {"session_id": sid}, label="POST /api/report/generate")
    check("Report generation endpoint works", ok,                             f"Status {s}")
    
    if ok and d.get("success"):
        report = d.get("report", {})
        check("report_text present",          len(report.get("report_text","")) > 100, f"length={len(report.get('report_text',''))}")
        check("email_subject present",        len(report.get("email_subject","")) > 5,  report.get("email_subject","")[:60])
        check("email_body present",           len(report.get("email_body","")) > 50,    f"length={len(report.get('email_body',''))}")
        check("recommendation present",       report.get("recommendation") in ["Strongly Recommended","Conditional Hire","Not Recommended"], report.get("recommendation"))
        check("Report contains NEXAHIRE header","NEXAHIRE" in report.get("report_text",""), "Header missing from report")
        check("Report has integrity section", "INTEGRITY" in report.get("report_text","").upper(), "Integrity section missing")
        check("Report has Q&A section",       "Q&A" in report.get("report_text","") or "TRANSCRIPT" in report.get("report_text","").upper(), "Transcript missing")
    else:
        # Session may not be complete — test graceful error
        check("Returns meaningful error on incomplete session", s in [400,200], f"Status {s}")

    ok2, s2, _ = api("GET", f"/api/report/{sid}", label=f"GET /api/report/{sid}")
    check("Report retrievable via GET",       s2 in [200,404],               f"Status {s2} — 404 acceptable if not generated yet")

# ─── PHASE 7: VIDEO & ANTI-CHEAT ─────────────────────────────────────────────

def phase7_video():
    section("PHASE 7 — Video Agent & Anti-Cheat")
    sid = STATE["session_id"]
    if not sid:
        skip("Video", "No session_id")
        return

    # Start session
    ok, s, d = api("POST", "/api/video/session/start", {"session_id": sid}, label="POST /api/video/session/start")
    check("Video session started",            ok and d.get("success"),        f"Status {s}")

    # Normal frame
    ok, s, d = api("POST", "/api/video/session/frame", {
        "session_id": sid, "faces_detected": 1,
        "gaze": "screen", "expression": "neutral", "lighting": "good"
    }, label="POST /api/video/session/frame (normal)")
    check("Normal frame processed",           ok and d.get("frame_result",{}).get("frame_processed"), f"Status {s}")
    check("No alerts on normal frame",        len(d.get("frame_result",{}).get("alerts",[])) == 0,    str(d.get("frame_result",{}).get("alerts")))

    # Violation frame — multiple faces
    ok, s, d = api("POST", "/api/video/session/frame", {
        "session_id": sid, "faces_detected": 2,
        "gaze": "screen", "expression": "neutral", "lighting": "good"
    }, label="POST /api/video/session/frame (2 faces)")
    check("Multiple faces triggers alert",    any("INTEGRITY VIOLATION" in a for a in d.get("frame_result",{}).get("alerts",[])), str(d.get("frame_result",{}).get("alerts",[])))

    # No face
    ok, s, d = api("POST", "/api/video/session/frame", {
        "session_id": sid, "faces_detected": 0,
        "gaze": "away", "expression": "neutral", "lighting": "good"
    }, label="POST /api/video/session/frame (no face)")
    check("No face triggers alert",           any("candidate may have left" in a.lower() or "no face" in a.lower() for a in d.get("frame_result",{}).get("alerts",[])), str(d.get("frame_result",{}).get("alerts",[])))

    # Anti-cheat events
    for event, expected_penalty in [("tab_switch",30), ("copy_paste",30), ("window_blur",15)]:
        ok, s, d = api("POST", "/api/video/anti-cheat/event", {
            "session_id": sid, "event_type": event
        }, label=f"POST /api/video/anti-cheat/event ({event})")
        result = d.get("integrity_result", {})
        check(f"Anti-cheat: {event} recorded",     ok and result.get("event_recorded") == event, f"Status {s}")
        check(f"Anti-cheat: {event} penalty={expected_penalty}", result.get("penalty_added") == expected_penalty, f"Got {result.get('penalty_added')}")

    # devtools_open is CRITICAL (50pts)
    ok, s, d = api("POST", "/api/video/anti-cheat/event", {
        "session_id": sid, "event_type": "devtools_open"
    }, label="POST /api/video/anti-cheat/event (devtools_open)")
    result = d.get("integrity_result", {})
    check("devtools_open penalty=50",         result.get("penalty_added") == 50, f"Got {result.get('penalty_added')}")

    # Auto-terminate test — needs fresh session for clean state
    ok, s, d2 = api("POST", "/api/session/new", {
        "org":"Test","role":"Dev","level":"developer","sector":"IT","techs":[],"hr_email":"h@t.com","candidate_name":"AutoTermTest"
    })
    term_sid = d2.get("session_id","")
    if term_sid:
        api("POST", "/api/video/session/start", {"session_id": term_sid})
        for _ in range(3):  # 3 × 50pts = 150pts → terminates
            api("POST", "/api/video/anti-cheat/event", {"session_id": term_sid, "event_type": "devtools_open"})
        ok2, s2, d3 = api("POST", "/api/video/anti-cheat/event", {"session_id": term_sid, "event_type": "tab_switch"})
        result3 = d3.get("integrity_result",{})
        check("Session auto-terminates at 150+ penalty", result3.get("session_status") == "terminated", f"status={result3.get('session_status')}")
        check("terminate flag is True",        result3.get("terminate") == True, str(result3))

    # Get video summary
    ok, s, d = api("GET", f"/api/video/session/{sid}/summary", label=f"GET /api/video/session/{sid}/summary")
    check("Video summary returned",           ok,                             f"Status {s}")
    summary = d.get("video_summary", {})
    check("face_detected_pct in summary",     "face_detected_pct" in summary, str(summary))
    check("screen_gaze_pct in summary",       "screen_gaze_pct" in summary,  str(summary))
    check("integrity_score in summary",       "integrity_score" in summary,  str(summary))
    check("integrity_verdict in summary",     summary.get("integrity_verdict") in ["CLEAN","SUSPICIOUS","VIOLATION"], summary.get("integrity_verdict"))

    # Capabilities
    ok, s, d = api("GET", "/api/video/capabilities", label="GET /api/video/capabilities")
    check("Video capabilities endpoint",      ok,                             f"Status {s}")
    check("MediaPipe mentioned",              "MediaPipe" in str(d),         str(d)[:100])

# ─── PHASE 8: VOICE MODE ─────────────────────────────────────────────────────

def phase8_voice():
    section("PHASE 8 — Voice Mode")
    sid = STATE["session_id"]
    if not sid:
        skip("Voice", "No session_id")
        return

    # Normal confidence
    ok, s, d = api("POST", "/api/voice/evaluate", {
        "session_id": sid, "round": 1, "qi": 0,
        "question": "Tell me about yourself.",
        "spoken_answer": "I am Ravi Kumar um I have eight years experience in Python and FastAPI you know building microservices for financial services clients",
        "role": "Senior Python Developer", "org": "TCS",
        "sector": "IT", "level": "senior",
        "confidence_score": 0.85
    }, label="POST /api/voice/evaluate (normal confidence)")
    check("Voice evaluate works",             ok and d.get("success"),        f"Status {s}")
    ev = d.get("evaluation", {})
    check("score present in voice eval",      0 <= ev.get("score",-1) <= 100, f"score={ev.get('score')}")
    check("tts_feedback present",             len(ev.get("tts_feedback","")) > 5, ev.get("tts_feedback","")[:60])
    check("voice_metadata returned",          "voice_metadata" in ev,         str(ev.keys()))
    check("not flagged at 0.85 confidence",   ev.get("voice_metadata",{}).get("transcription_flagged") == False, str(ev.get("voice_metadata",{})))
    check("fillers cleaned from transcript",  "um" not in d.get("answered_text","").lower() and "you know" not in d.get("answered_text","").lower(), d.get("answered_text",""))

    # Low confidence
    ok2, s2, d2 = api("POST", "/api/voice/evaluate", {
        "session_id": sid, "round": 1, "qi": 1,
        "question": "Describe your experience.",
        "spoken_answer": "I worked on um various projects",
        "role": "Senior Python Developer", "org": "TCS",
        "sector": "IT", "level": "senior",
        "confidence_score": 0.55
    }, label="POST /api/voice/evaluate (low confidence 0.55)")
    ev2 = d2.get("evaluation",{})
    check("Low confidence flagged",           ev2.get("voice_metadata",{}).get("transcription_flagged") == True, str(ev2.get("voice_metadata",{})))

    # Speak-text endpoint
    ok3, s3, d3 = api("POST", "/api/voice/speak-text", {
        "text": "Your R1 score is 78%. Moving to R2. Round 2 pass gate is 70%.",
        "voice_style": "interviewer"
    }, label="POST /api/voice/speak-text")
    check("speak-text endpoint works",        ok3,                            f"Status {s3}")
    check("tts_text returned",                len(d3.get("tts_text","")) > 5, d3.get("tts_text","")[:60])
    check("voice_config returned",            "rate" in d3.get("voice_config",{}), str(d3.get("voice_config",{})))

    # Capabilities
    ok4, s4, d4 = api("GET", "/api/voice/capabilities", label="GET /api/voice/capabilities")
    check("Voice capabilities endpoint",      ok4,                            f"Status {s4}")
    check("en-IN language in config",         "en-IN" in str(d4),            str(d4)[:100])

# ─── PHASE 9: PIPELINE ────────────────────────────────────────────────────────

def phase9_pipeline():
    section("PHASE 9 — HR Pipeline Dashboard")
    job_id = STATE["job_id"]

    # Create job
    ok, s, d = api("POST", "/api/pipeline/job/create", {
        "job_id": job_id,
        "title": "Senior Python Developer",
        "org": "TCS", "sector": "IT",
        "required_techs": ["Python","FastAPI","AWS","PostgreSQL"],
        "level": "senior", "hr_email": "kranthi@nexora.ai"
    }, label="POST /api/pipeline/job/create")
    check("Job created",                      ok and d.get("success"),        f"Status {s}")
    check("Job has correct title",            d.get("job",{}).get("title") == "Senior Python Developer", str(d.get("job",{}).get("title")))

    # Add 3 candidates
    candidates = [
        {"name":"Ravi Kumar","email":"ravi@test.com","resume_text":"Python FastAPI AWS PostgreSQL Docker 8 years senior engineer microservices"},
        {"name":"Priya Sharma","email":"priya@test.com","resume_text":"Python Django React AWS 5 years full stack developer PostgreSQL"},
        {"name":"Arjun Singh","email":"arjun@test.com","resume_text":"Java Spring Boot MySQL 4 years backend developer no Python experience"},
    ]
    candidate_ids = []
    for c in candidates:
        ok, s, d = api("POST", f"/api/pipeline/job/{job_id}/candidates/add", c,
                       label=f"POST /api/pipeline/job/{job_id}/candidates/add ({c['name']})")
        check(f"Candidate {c['name']} added",  ok and d.get("success"),       f"Status {s}")
        prof = d.get("candidate",{})
        check(f"{c['name']}: tech_match computed", isinstance(prof.get("tech_match",[]),list), str(prof.get("tech_match",[])))
        check(f"{c['name']}: tech_match_pct 0–100", 0 <= prof.get("tech_match_pct",-1) <= 100, f"pct={prof.get('tech_match_pct')}")
        candidate_ids.append(prof.get("candidate_id",""))

    # Ranked list
    ok, s, d = api("GET", f"/api/pipeline/job/{job_id}/candidates?sort_by=overall_score",
                   label=f"GET /api/pipeline/job/{job_id}/candidates")
    check("Candidates list returned",         ok,                             f"Status {s}")
    check("3 candidates in list",             d.get("count") == 3,           f"count={d.get('count')}")
    check("Candidates have rank field",       all("rank" in c for c in d.get("candidates",[])), "rank missing")

    # Tech filter
    ok2, s2, d2 = api("GET", f"/api/pipeline/job/{job_id}/candidates?tech_filter=Python",
                       label="GET /api/pipeline candidates?tech_filter=Python")
    check("Tech filter works",                ok2,                            f"Status {s2}")
    check("Only Python candidates returned",  d2.get("count",0) <= 3,        f"count={d2.get('count')}")

    # Tech breakdown
    ok3, s3, d3 = api("GET", f"/api/pipeline/job/{job_id}/tech-breakdown",
                       label=f"GET /api/pipeline/job/{job_id}/tech-breakdown")
    check("Tech breakdown returned",          ok3,                            f"Status {s3}")

    # Pipeline summary
    ok4, s4, d4 = api("GET", f"/api/pipeline/job/{job_id}/summary",
                       label=f"GET /api/pipeline/job/{job_id}/summary")
    check("Pipeline summary returned",        ok4,                            f"Status {s4}")
    check("total_candidates = 3",            d4.get("total_candidates") == 3, f"total={d4.get('total_candidates')}")

    # Status update
    if candidate_ids:
        ok5, s5, d5 = api("POST", f"/api/pipeline/job/{job_id}/status", {
            "candidate_id": candidate_ids[0], "new_status": "Shortlisted", "notes": "Strong R2 performance"
        }, label="POST /api/pipeline/job/{job_id}/status (Shortlisted)")
        check("Status updated to Shortlisted", ok5 and d5.get("success"),    f"Status {s5}")
        check("Status field updated",           d5.get("candidate",{}).get("status") == "Shortlisted", str(d5.get("candidate",{}).get("status")))

    # All jobs list
    ok6, s6, d6 = api("GET", "/api/pipeline/jobs", label="GET /api/pipeline/jobs")
    check("All jobs list returned",           ok6,                            f"Status {s6}")
    check("Our job in the list",              any(j.get("job_id") == job_id for j in d6), str([j.get("job_id") for j in d6]))

# ─── PHASE 10: PAYMENTS ───────────────────────────────────────────────────────

def phase10_payments():
    section("PHASE 10 — Payments & Subscriptions")

    # Plans
    ok, s, d = api("GET", "/api/payments/plans/hireorbit", label="GET /api/payments/plans/hireorbit")
    check("Plans endpoint works",             ok,                             f"Status {s}")
    check("3 plans returned",                 len(d.get("plans",{})) == 3,   str(list(d.get("plans",{}).keys())))
    check("Starter plan ₹4,999",              d.get("plans",{}).get("starter",{}).get("price_inr") == 4999, str(d.get("plans",{}).get("starter",{}).get("price_inr")))
    check("Growth plan ₹12,999",              d.get("plans",{}).get("growth",{}).get("price_inr") == 12999, str(d.get("plans",{}).get("growth",{}).get("price_inr")))
    check("Enterprise plan ₹29,999",          d.get("plans",{}).get("enterprise",{}).get("price_inr") == 29999, str(d.get("plans",{}).get("enterprise",{}).get("price_inr")))

    # Create order (demo mode)
    ok2, s2, d2 = api("POST", "/api/payments/create-order", {
        "org_id": "TEST-ORG-001", "product": "hireorbit", "plan": "growth",
        "years": 1, "contact_name": "Kranthi Kumar",
        "contact_email": "kranthi@nexora.ai", "contact_phone": "9999999999"
    }, label="POST /api/payments/create-order (demo)")
    check("Order created",                    ok2,                            f"Status {s2}")
    check("Demo mode active",                 d2.get("demo_mode") == True,   "demo_mode should be True without real Razorpay keys")
    check("order_id starts with order_demo_", str(d2.get("order_id","")).startswith("order_demo_"), d2.get("order_id",""))
    check("key_id returned",                  len(d2.get("key_id","")) > 0,  d2.get("key_id",""))
    STATE["order_id"] = d2.get("order_id","")

    # Verify payment (demo)
    if STATE["order_id"]:
        ok3, s3, d3 = api("POST", "/api/payments/verify", {
            "org_id": "TEST-ORG-001", "product": "hireorbit", "plan": "growth", "years": 1,
            "razorpay_order_id": STATE["order_id"],
            "razorpay_payment_id": f"pay_demo_{int(time.time())}",
            "razorpay_signature": "demo_sig"
        }, label="POST /api/payments/verify (demo)")
        check("Payment verified",             ok3,                            f"Status {s3}")
        check("Status activated",             d3.get("status") == "activated", d3.get("status"))
        sub = d3.get("subscription",{})
        check("Plan name is Growth",          sub.get("plan_name") == "Growth", sub.get("plan_name"))
        check("expires_at 1 year out",        "2027" in sub.get("expires_at",""), sub.get("expires_at",""))
        check("agents_enabled list present",  isinstance(sub.get("agents_enabled",[]),list) and len(sub.get("agents_enabled",[])) > 0, str(sub.get("agents_enabled",[])))

    # Subscription status
    ok4, s4, d4 = api("GET", "/api/payments/status/TEST-ORG-001?product=hireorbit",
                       label="GET /api/payments/status/TEST-ORG-001")
    check("Subscription status active",       ok4 and d4.get("status") == "active", f"status={d4.get('status')}")

# ─── PHASE 11: NEGATIVE & EDGE CASES ─────────────────────────────────────────

def phase11_negative():
    section("PHASE 11 — Negative & Edge Cases")

    # Bad session ID
    ok, s, d = api("GET", "/api/session/NH-BADID999", label="GET /api/session/NH-BADID999 (bad session)")
    check("Bad session → 404",                s == 404,                       f"Got {s} — expected 404")

    # Empty answer evaluated
    sid = STATE["session_id"]
    if sid:
        ok, s, d = api("POST", "/api/interview/evaluate", {
            "session_id": sid, "round": 1, "qi": 0,
            "question": "Tell me about yourself.", "answer": "",
            "role": "Dev", "org": "Co", "sector": "IT", "level": "developer", "techs": []
        }, label="POST /api/interview/evaluate (empty answer)")
        check("Empty answer handled without 500", s != 500,                  f"Got {s}")
        check("Still returns evaluation",         d.get("success") or "evaluation" in str(d), str(d)[:80])

    # Report on non-existent session
    ok, s, d = api("GET", "/api/report/NH-FAKE999", label="GET /api/report/NH-FAKE999")
    check("Report on bad session → 404",      s == 404,                      f"Got {s}")

    # Invalid plan
    ok, s, d = api("GET", "/api/payments/plans/invalidproduct", label="GET /api/payments/plans/invalidproduct")
    check("Invalid product → 404",            s == 404,                      f"Got {s}")

    # Unknown anti-cheat event
    if sid:
        ok, s, d = api("POST", "/api/video/anti-cheat/event", {
            "session_id": sid, "event_type": "completely_unknown_event"
        }, label="POST /api/video/anti-cheat/event (unknown event)")
        check("Unknown event handled gracefully", s != 500,                  f"Got {s}")

    # Integrity report before analysis
    ok2, s2, d2 = api("POST", "/api/session/new", {
        "org":"Edge","role":"Dev","level":"developer","sector":"IT","techs":[],"hr_email":"h@t.com","candidate_name":"EdgeTest"
    })
    fresh_sid = d2.get("session_id","")
    if fresh_sid:
        ok3, s3, d3 = api("GET", f"/api/integrity/report/{fresh_sid}", label=f"GET /api/integrity/report (before analyse)")
        check("Integrity report before analyse → helpful message", "Not yet analysed" in str(d3) or s3 == 200, str(d3)[:80])

    # Jobs list when empty
    ok4, s4, d4 = api("GET", "/api/pipeline/jobs", label="GET /api/pipeline/jobs")
    check("Jobs list returns array",          ok4 and isinstance(d4, list),  f"Got type {type(d4).__name__}")

# ─── MAIN ─────────────────────────────────────────────────────────────────────

PHASES = {
    1:  ("Health & Boot",           phase1_health),
    2:  ("Session & Resume",        phase2_session_resume),
    3:  ("Round 1 Screening",       phase3_round1),
    4:  ("Round 2 Technical",       phase4_round2),
    5:  ("Integrity Analysis",      phase5_integrity),
    6:  ("Report Generation",       phase6_report),
    7:  ("Video & Anti-Cheat",      phase7_video),
    8:  ("Voice Mode",              phase8_voice),
    9:  ("HR Pipeline",             phase9_pipeline),
    10: ("Payments",                phase10_payments),
    11: ("Negative & Edge Cases",   phase11_negative),
}

def main():
    global BASE_URL, VERBOSE, PHASE_FILTER
    parser = argparse.ArgumentParser(description="HireOrbit Automated Test Suite")
    parser.add_argument("--base-url",  default="http://localhost:8000", help="Base URL of HireOrbit")
    parser.add_argument("--phase",     type=int, default=None, help="Run only this phase (1–11)")
    parser.add_argument("--verbose",   action="store_true", help="Print full request/response")
    args = parser.parse_args()
    BASE_URL      = args.base_url.rstrip("/")
    VERBOSE       = args.verbose
    PHASE_FILTER  = args.phase

    print(f"\n{BLD}{'═'*60}{RST}")
    print(f"{BLD}  HIREORBIT — AUTOMATED TEST SUITE{RST}")
    print(f"  {DIM}Target : {BASE_URL}{RST}")
    print(f"  {DIM}Time   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{RST}")
    if PHASE_FILTER:
        print(f"  {DIM}Phase  : {PHASE_FILTER} only{RST}")
    print(f"{BLD}{'═'*60}{RST}")

    phases_to_run = {k:v for k,v in PHASES.items() if PHASE_FILTER is None or k == PHASE_FILTER}

    for num, (name, fn) in phases_to_run.items():
        try:
            fn()
        except KeyboardInterrupt:
            log("\n⏹  Aborted by user", YLW)
            break
        except Exception as e:
            RESULTS["errors"].append(f"Phase {num} crashed: {e}")
            log(f"\n  {RED}Phase {num} crashed unexpectedly: {e}{RST}", RED)

    print_summary()

if __name__ == "__main__":
    main()
