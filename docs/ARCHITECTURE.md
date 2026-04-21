# 🎯 PROJECT COMMAND CENTER (PCC)

**Mission Control untuk Ekosistem Aplikasi MS Hadianto**

*"Curious → Coding → Deploy → Repeat, now with full visibility."*

---

## 📐 Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────────┐
│                    WHATSAPP (08159658833)                       │
│  Commands: /status  /deploy  /logs  /restart  /digest  /ai      │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │   WAHA Gateway      │
                    │  (WhatsApp HTTP)    │
                    └──────────┬──────────┘
                               │
            ┌──────────────────▼──────────────────┐
            │    PCC CORE API (FastAPI)           │
            │  - Auth (JWT + WA number whitelist) │
            │  - Command Router                   │
            │  - Agentic AI (Groq LLaMA)          │
            └──┬─────────┬──────────┬─────────┬──┘
               │         │          │         │
      ┌────────▼──┐ ┌────▼───┐ ┌────▼────┐ ┌──▼────────┐
      │ SSH Agent │ │Webhook │ │ GitHub  │ │ Supabase  │
      │ Monitor   │ │Receiver│ │ API     │ │ Admin API │
      └────┬──────┘ └───┬────┘ └────┬────┘ └─────┬─────┘
           │            │           │             │
     ┌─────▼─────┐      │     ┌─────▼─────┐      │
     │ 4 VPS     │      │     │ 91+ repos │      │
     │ SumoPod   │      │     │ mshadianto│      │
     └───────────┘      │     └───────────┘      │
                        │                         │
                  ┌─────▼─────────────────────────▼─────┐
                  │   PostgreSQL (Supabase)             │
                  │  - projects, deployments,           │
                  │  - incidents, metrics, commands_log │
                  └──────────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │  REACT DASHBOARD    │
                    │  pcc.bpkhlimited... │
                    └─────────────────────┘
```

## 🎯 Core Capabilities

### 1. Project Registry (Single Source of Truth)
Semua aplikasi tercatat dengan metadata lengkap:
- **Identity**: name, slug, description, domain
- **Infra**: vps_ip, ssh_user, port, service_name (systemd/docker)
- **Stack**: tech_stack (React/FastAPI/Node), framework, runtime
- **Repo**: github_url, branch, last_commit_sha
- **Supabase**: project_ref, database_url (encrypted)
- **Status**: lifecycle (dev/staging/prod/sunset), health, last_deploy
- **Business**: client, priority, tags (BPKH, personal, hackathon)

### 2. Multi-Source Health Monitoring
- **SSH Agent** (pull): every 5 min — cek uptime, disk, CPU, RAM, service status
- **Webhook** (push): aplikasi self-report via `/api/heartbeat` dengan token
- **HTTP Probe**: cek endpoint `/health` atau landing page (status 200?)
- **GitHub Webhook**: deteksi push/PR/deploy events otomatis
- **Supabase Metrics**: database size, active connections, API requests

### 3. WhatsApp Command Interface
Natural language + slash commands:
```
/status              → ringkasan semua proyek
/status nasab        → detail 1 proyek
/deploy bayan main   → trigger deploy dari branch main
/logs warmindo 50    → last 50 lines log
/restart padelpro    → restart service
/digest              → summary harian (otomatis jam 07:00 WIB)
/incidents           → list isu terbuka
/ai <pertanyaan>     → tanya ke AI tentang portfolio
```
AI mode dengan Groq LLaMA untuk:
- "Aplikasi mana yang butuh perhatian minggu ini?"
- "Summary semua deploy bulan ini"
- "Repo mana yang commit-nya paling aktif?"

### 4. Automation & Alerts
- **Proactive alerts**: VPS down > 2 menit → WA notif
- **Deploy notifications**: GitHub push → CI/CD → notif sukses/gagal
- **Daily digest** 07:00 WIB: status semua proyek, pending tasks
- **Weekly report** Senin pagi: activity, commits, deployments
- **Disk warning**: > 80% disk usage → alert

### 5. Dashboard Web (React)
- **Grid view**: kartu proyek dengan status real-time
- **VPS view**: 4 SumoPod servers dengan metrics live
- **Timeline**: deploy history, incidents, commits
- **Quick actions**: deploy, restart, view logs tanpa SSH manual
- **AI chat**: embedded chat untuk query natural language

## 🗂️ Database Schema (PostgreSQL di Supabase)

### Tables
1. `projects` — project registry
2. `vps_servers` — 4 VPS SumoPod metadata
3. `deployments` — deploy history
4. `health_checks` — time-series health data
5. `incidents` — isu/downtime
6. `commands_log` — audit log WA commands
7. `github_events` — webhook events
8. `ai_conversations` — history chat AI
9. `tasks` — todo per project (kanban)
10. `secrets` — encrypted credentials (vault pattern)

## 🛡️ Security
- WhatsApp sender whitelist (hanya 08159658833 dan nomor yang di-approve)
- JWT untuk dashboard auth
- SSH keys dengan passphrase, stored in encrypted vault
- Webhook secrets per project (HMAC verification)
- Row Level Security di Supabase
- Rate limiting per command
- Audit trail lengkap untuk semua aksi

## 🚀 Deployment Target
**VPS SumoPod: 43.157.213.14** (warmindo VPS dengan aaPanel yang sudah ada)
- Docker Compose: backend + postgres + redis + waha + nginx
- Subdomain: `pcc.mshadianto.my.id` (Cloudflare zone)
- SSL via Cloudflare proxy atau Let's Encrypt

## 📊 Tech Stack
| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite + TypeScript + Tailwind + shadcn/ui |
| Backend | FastAPI (Python 3.11) + async SQLAlchemy |
| Database | PostgreSQL 16 (Supabase atau self-hosted) |
| Cache/Queue | Redis 7 |
| WA Gateway | WAHA (WhatsApp HTTP API) |
| SSH | Paramiko (Python) + asyncssh |
| AI | Groq LLaMA 3.3 70B |
| Monitoring | Prometheus + Grafana (optional) |
| Container | Docker Compose |
| Reverse Proxy | Nginx (aaPanel) atau Caddy |

## 📅 Rollout Plan
- **Phase 1 (Week 1)**: Registry + Dashboard view + SSH agent basic
- **Phase 2 (Week 2)**: WhatsApp bot + commands dasar
- **Phase 3 (Week 3)**: AI mode + automation + digest
- **Phase 4 (Week 4)**: Production hardening + polish
