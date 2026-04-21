-- ════════════════════════════════════════════════════════════════
--  PROJECT COMMAND CENTER (PCC) - DATABASE SCHEMA
--  PostgreSQL 16 / Supabase compatible
--  Author: MS Hadianto
-- ════════════════════════════════════════════════════════════════

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";  -- untuk AI embeddings

-- ───────────────────────────────────────────────
-- 1. VPS SERVERS
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS vps_servers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    ip_address INET NOT NULL UNIQUE,
    hostname VARCHAR(255),
    ssh_port INTEGER DEFAULT 22,
    ssh_user VARCHAR(50) DEFAULT 'root',
    provider VARCHAR(50) DEFAULT 'sumopod',
    location VARCHAR(100),
    os VARCHAR(100),
    specs JSONB DEFAULT '{}',  -- {cpu, ram_gb, disk_gb}
    panel VARCHAR(50),  -- 'aapanel', 'none', 'coolify'
    tags TEXT[] DEFAULT '{}',
    notes TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ───────────────────────────────────────────────
-- 2. PROJECTS (inti registry)
-- ───────────────────────────────────────────────
CREATE TYPE project_lifecycle AS ENUM ('idea','dev','staging','prod','maintenance','sunset');
CREATE TYPE project_priority AS ENUM ('low','medium','high','critical');
CREATE TYPE health_status AS ENUM ('healthy','degraded','down','unknown');

CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    slug VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    emoji VARCHAR(10),                         -- 🕌 untuk BAYAN, 🌳 untuk NASAB dsb
    
    -- Classification
    category VARCHAR(50),                       -- 'grc', 'islamic-finance', 'ecommerce', 'community'
    client VARCHAR(100),                        -- 'BPKH', 'personal', 'hackathon', 'community'
    lifecycle project_lifecycle DEFAULT 'dev',
    priority project_priority DEFAULT 'medium',
    
    -- Tech stack
    tech_stack TEXT[] DEFAULT '{}',             -- ['React','FastAPI','Supabase']
    framework VARCHAR(100),
    runtime VARCHAR(100),                       -- 'node:20', 'python:3.11'
    
    -- Hosting
    vps_id UUID REFERENCES vps_servers(id) ON DELETE SET NULL,
    deployment_type VARCHAR(50),                -- 'docker','systemd','cloudflare-pages','vercel','static'
    service_name VARCHAR(100),                  -- nama systemd/docker service
    port INTEGER,
    domain VARCHAR(255),
    
    -- Source control
    github_repo VARCHAR(200),                   -- 'mshadianto/bayan_ai'
    github_url VARCHAR(500),
    default_branch VARCHAR(50) DEFAULT 'main',
    last_commit_sha VARCHAR(40),
    last_commit_at TIMESTAMPTZ,
    
    -- Supabase linkage
    supabase_project_ref VARCHAR(50),
    
    -- Health
    health_status health_status DEFAULT 'unknown',
    health_check_url VARCHAR(500),              -- URL yang di-probe (mis. https://bayan.bpkhlimited.com/health)
    health_check_method VARCHAR(10) DEFAULT 'GET',
    health_last_checked TIMESTAMPTZ,
    uptime_percentage NUMERIC(5,2),             -- last 30 days
    
    -- Business
    tags TEXT[] DEFAULT '{}',
    notes TEXT,
    documentation_url VARCHAR(500),
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_deployed_at TIMESTAMPTZ,
    
    CONSTRAINT valid_slug CHECK (slug ~* '^[a-z0-9][a-z0-9_-]*$')
);

CREATE INDEX idx_projects_lifecycle ON projects(lifecycle);
CREATE INDEX idx_projects_health ON projects(health_status);
CREATE INDEX idx_projects_vps ON projects(vps_id);
CREATE INDEX idx_projects_tags ON projects USING GIN(tags);

-- ───────────────────────────────────────────────
-- 3. DEPLOYMENTS (history)
-- ───────────────────────────────────────────────
CREATE TYPE deployment_status AS ENUM ('pending','running','success','failed','rolled_back');

CREATE TABLE IF NOT EXISTS deployments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status deployment_status DEFAULT 'pending',
    branch VARCHAR(100),
    commit_sha VARCHAR(40),
    commit_message TEXT,
    triggered_by VARCHAR(100),                  -- 'whatsapp:08159...', 'github:push', 'manual:web'
    duration_seconds INTEGER,
    logs TEXT,
    error_message TEXT,
    rollback_of UUID REFERENCES deployments(id),
    started_at TIMESTAMPTZ DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);

CREATE INDEX idx_deployments_project ON deployments(project_id, started_at DESC);

-- ───────────────────────────────────────────────
-- 4. HEALTH CHECKS (time-series)
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS health_checks (
    id BIGSERIAL PRIMARY KEY,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    vps_id UUID REFERENCES vps_servers(id) ON DELETE CASCADE,
    check_type VARCHAR(20),                     -- 'http','ssh','webhook'
    status health_status,
    response_time_ms INTEGER,
    http_status_code INTEGER,
    metrics JSONB DEFAULT '{}',                 -- {cpu, ram, disk, load_avg}
    error_message TEXT,
    checked_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_health_project_time ON health_checks(project_id, checked_at DESC);
CREATE INDEX idx_health_vps_time ON health_checks(vps_id, checked_at DESC);

-- ───────────────────────────────────────────────
-- 5. INCIDENTS
-- ───────────────────────────────────────────────
CREATE TYPE incident_severity AS ENUM ('low','medium','high','critical');
CREATE TYPE incident_status AS ENUM ('open','acknowledged','investigating','resolved','closed');

CREATE TABLE IF NOT EXISTS incidents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    vps_id UUID REFERENCES vps_servers(id) ON DELETE SET NULL,
    title VARCHAR(300) NOT NULL,
    description TEXT,
    severity incident_severity DEFAULT 'medium',
    status incident_status DEFAULT 'open',
    detected_at TIMESTAMPTZ DEFAULT NOW(),
    acknowledged_at TIMESTAMPTZ,
    resolved_at TIMESTAMPTZ,
    resolution_notes TEXT,
    notification_sent BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_incidents_status ON incidents(status);
CREATE INDEX idx_incidents_project ON incidents(project_id);

-- ───────────────────────────────────────────────
-- 6. TASKS (Kanban per project)
-- ───────────────────────────────────────────────
CREATE TYPE task_status AS ENUM ('backlog','todo','in_progress','review','done','archived');

CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    status task_status DEFAULT 'todo',
    priority project_priority DEFAULT 'medium',
    due_date DATE,
    completed_at TIMESTAMPTZ,
    tags TEXT[] DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_tasks_project_status ON tasks(project_id, status);

-- ───────────────────────────────────────────────
-- 7. COMMANDS LOG (audit WA commands)
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS commands_log (
    id BIGSERIAL PRIMARY KEY,
    source VARCHAR(20),                         -- 'whatsapp','dashboard','api','cron'
    sender VARCHAR(100),                        -- 08159658833
    command TEXT,
    parsed_intent JSONB,
    response TEXT,
    success BOOLEAN,
    duration_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_commands_sender_time ON commands_log(sender, created_at DESC);

-- ───────────────────────────────────────────────
-- 8. GITHUB EVENTS
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS github_events (
    id BIGSERIAL PRIMARY KEY,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    event_type VARCHAR(50),                     -- 'push','pull_request','release'
    repo VARCHAR(200),
    branch VARCHAR(100),
    actor VARCHAR(100),
    commit_sha VARCHAR(40),
    commit_message TEXT,
    payload JSONB,
    processed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ───────────────────────────────────────────────
-- 9. SECRETS VAULT (encrypted)
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS secrets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    vps_id UUID REFERENCES vps_servers(id) ON DELETE CASCADE,
    key_name VARCHAR(100) NOT NULL,
    value_encrypted BYTEA NOT NULL,             -- encrypted dengan pgcrypto
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(project_id, key_name),
    UNIQUE(vps_id, key_name)
);

-- ───────────────────────────────────────────────
-- 10. AI CONVERSATIONS (untuk context)
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS ai_conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sender VARCHAR(100),
    user_message TEXT,
    ai_response TEXT,
    intent VARCHAR(100),
    project_context UUID REFERENCES projects(id),
    tokens_used INTEGER,
    model VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ───────────────────────────────────────────────
-- 11. NOTIFICATION PREFERENCES
-- ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notification_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    recipient VARCHAR(100),                     -- WA number
    event_type VARCHAR(50),                     -- 'deploy_failed', 'vps_down', 'daily_digest'
    severity_min incident_severity DEFAULT 'medium',
    project_filter UUID[] DEFAULT '{}',
    enabled BOOLEAN DEFAULT TRUE,
    schedule_cron VARCHAR(50),                  -- untuk digest: '0 0 * * *' (07:00 WIB = 00:00 UTC)
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ───────────────────────────────────────────────
-- VIEWS: Dashboard aggregations
-- ───────────────────────────────────────────────
CREATE OR REPLACE VIEW v_project_dashboard AS
SELECT
    p.id,
    p.slug,
    p.name,
    p.emoji,
    p.lifecycle,
    p.priority,
    p.health_status,
    p.domain,
    p.github_repo,
    p.last_deployed_at,
    p.health_last_checked,
    v.name AS vps_name,
    v.ip_address AS vps_ip,
    (SELECT COUNT(*) FROM incidents i WHERE i.project_id = p.id AND i.status IN ('open','investigating')) AS open_incidents,
    (SELECT COUNT(*) FROM tasks t WHERE t.project_id = p.id AND t.status NOT IN ('done','archived')) AS open_tasks,
    (SELECT MAX(d.started_at) FROM deployments d WHERE d.project_id = p.id AND d.status = 'success') AS last_success_deploy
FROM projects p
LEFT JOIN vps_servers v ON v.id = p.vps_id
WHERE p.lifecycle != 'sunset';

-- ───────────────────────────────────────────────
-- FUNCTIONS: Update timestamps
-- ───────────────────────────────────────────────
CREATE OR REPLACE FUNCTION update_timestamp() RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_projects_updated BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_vps_updated BEFORE UPDATE ON vps_servers
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_tasks_updated BEFORE UPDATE ON tasks
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- ───────────────────────────────────────────────
-- SEED DATA: 4 VPS SumoPod Pak Sopian
-- ───────────────────────────────────────────────
INSERT INTO vps_servers (name, ip_address, hostname, provider, panel, tags, notes) VALUES
('sumopod-warmindo', '43.157.213.14', 'ssh.sumopod', 'sumopod', 'aapanel',
  ARRAY['warmindo','aapanel','production'],
  'VPS utama dengan aaPanel. Host warmindodjayarasa.biz.id dan rencana jadi host PCC.'),
('sumopod-bayan',    '43.128.106.71', 'ssh.sumopod', 'sumopod', 'none',
  ARRAY['bayan','bpkh','production'],
  'VPS untuk BAYAN AI - bayan.bpkhlimited.com. Sudah stabil sejak migrasi dari Netlify.'),
('sumopod-03',       '43.157.225.254','ssh.sumopod', 'sumopod', 'none',
  ARRAY['staging'],
  'VPS ketiga - untuk didiscover/didefinisikan'),
('sumopod-04',       '43.157.247.84', 'ssh.sumopod', 'sumopod', 'none',
  ARRAY['staging'],
  'VPS keempat - untuk didiscover/didefinisikan')
ON CONFLICT (ip_address) DO NOTHING;

-- ───────────────────────────────────────────────
-- SEED: Project portfolio MS Hadianto (starter)
-- ───────────────────────────────────────────────
INSERT INTO projects (slug, name, emoji, description, category, client, lifecycle, priority, tech_stack, github_repo, domain) VALUES
('bayan-ai', 'BAYAN AI', '🕌', 'AI untuk BPKH Limited - live di bayan.bpkhlimited.com', 'grc', 'BPKH', 'prod', 'high',
  ARRAY['React','TypeScript','Vite'], 'mshadianto/bayan_ai', 'bayan.bpkhlimited.com'),
('nasab', 'NASAB - Jaga Nasabmu', '🌳', 'Family genealogy SaaS v8.1.0, 53 features', 'community', 'personal', 'prod', 'high',
  ARRAY['HTML','Cloudflare Pages'], 'mshadianto/nasab', 'nasab.biz.id'),
('padelpro', 'PadelPro', '🎾', 'PWA padel coaching dengan live scoring', 'community', 'personal', 'prod', 'medium',
  ARRAY['React','PWA'], 'mshadianto/padelpro', NULL),
('ecochain', 'EcoChain AI Marketplace', '♻️', 'Waste circular economy platform (Hackathon DIGDAYA)', 'ecommerce', 'hackathon', 'dev', 'high',
  ARRAY['React','Supabase','Gemini Vision','Groq'], 'mshadianto/ecochain', NULL),
('waqfi', 'WaqFi', '🕋', 'Tokenized waqf platform (Hackathon DIGDAYA)', 'islamic-finance', 'hackathon', 'dev', 'high',
  ARRAY['Solidity','Go','Node.js','Next.js'], 'mshadianto/waqfi', NULL),
('warmindo', 'Warmindo Djaya Rasa', '🍜', 'Website + ordering system', 'ecommerce', 'personal', 'dev', 'medium',
  ARRAY['WordPress','aaPanel'], NULL, 'warmindodjayarasa.biz.id'),
('dawwin', 'DAWWIN', '📝', 'Audit documentation platform dengan AI C4R', 'grc', 'BPKH', 'prod', 'medium',
  ARRAY['React','GitHub Pages'], 'mshadianto/dawwin', 'mshadianto.github.io/dawwin'),
('dalil', 'DALIL', '⚖️', 'Legal intelligence RAG untuk regulasi BPKH', 'grc', 'BPKH', 'dev', 'medium',
  ARRAY['FastAPI','pgvector','Streamlit'], 'mshadianto/dalil', NULL),
('hews', 'HEWS - Hajj Early Warning', '🕋', 'Agentic RAG untuk Istithaah (hajj readiness) dan ALM risk', 'grc', 'BPKH', 'dev', 'high',
  ARRAY['n8n','FastAPI','pgvector','Streamlit'], 'mshadianto/hews', NULL),
('trailforge', 'TrailForge Ultra', '🏃', 'Trail running app v4 dengan GPX parsing', 'community', 'personal', 'dev', 'low',
  ARRAY['React','PWA'], 'mshadianto/trailforge', NULL),
('personal-cms', 'Personal CMS', '💎', 'Portfolio di mshadianto.my.id', 'community', 'personal', 'prod', 'medium',
  ARRAY['Cloudflare Workers','D1'], NULL, 'mshadianto.my.id')
ON CONFLICT (slug) DO NOTHING;

-- RLS (Row Level Security) - optional untuk Supabase
-- ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
-- CREATE POLICY projects_all ON projects FOR ALL USING (true);
