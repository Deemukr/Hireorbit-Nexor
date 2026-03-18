-- HireOrbit Core — Database Schema (Supabase/Postgres)
-- Enforces RBAC via Row Level Security (RLS)

-- 1. Tables
CREATE TABLE IF NOT EXISTS candidates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interviews (
    id TEXT PRIMARY KEY,
    candidate_id UUID REFERENCES candidates(id),
    candidate_name TEXT,
    role TEXT,
    status TEXT DEFAULT 'pending', -- pending, started, completed, terminated
    overall_score FLOAT,
    integrity_score FLOAT,
    verdict TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interview_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id TEXT REFERENCES interviews(id),
    event_type TEXT NOT NULL,
    payload JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agent_outputs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id TEXT REFERENCES interviews(id),
    agent_name TEXT NOT NULL,
    output JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS score_timeline (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id TEXT REFERENCES interviews(id),
    round INTEGER,
    qi INTEGER,
    score FLOAT,
    dimension_scores JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id TEXT REFERENCES interviews(id) UNIQUE,
    full_json JSONB,
    pdf_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. RLS Policies (Placeholder — requires 'auth.uid()' and 'user_roles' table in real Supabase)
ALTER TABLE interviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_outputs ENABLE ROW LEVEL SECURITY;

-- Candidates can only see their own interview
-- CREATE POLICY candidate_view_own ON interviews FOR SELECT USING (id = current_setting('app.current_interview_id'));
-- Admin can see everything
-- CREATE POLICY admin_all_access ON interviews TO authenticated USING (auth.jwt() ->> 'role' = 'admin');
