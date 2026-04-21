# 🎯 PROJECT COMMAND CENTER

**Mission Control untuk Ekosistem Aplikasi MS Hadianto**

Self-hosted platform untuk mengelola seluruh portfolio aplikasi yang tersebar di 4 VPS SumoPod, Supabase, dan 91+ GitHub repos. Dikontrol lewat dashboard web atau WhatsApp.

```
  Curious → Coding → Deploy → Repeat
                                    ↓
                        now with full visibility.
```

---

## ✨ Fitur Utama

🎯 **Single Source of Truth** — registry semua proyek dengan metadata lengkap (stack, VPS, repo, domain, status)

📊 **Multi-Source Health Monitoring** — SSH agent untuk 4 VPS + HTTP probe + GitHub webhook + app heartbeat

📱 **WhatsApp Command Interface** — control portfolio dari WA 08159658833 dengan slash commands + natural language AI

🤖 **Agentic AI Mode** — tanya apapun tentang portfolio, dijawab Groq LLaMA 3.3 70B dengan context real-time

🚨 **Smart Alerting** — auto-detect incident (VPS down, disk >90%, HTTP 5xx), kirim WA dengan deduplication

📆 **Daily Digest** — ringkasan harian otomatis jam 07:00 WIB ke WA

🎨 **Beautiful Dashboard** — mission-control aesthetic dengan dark theme + gold accents

---

## 📐 Arsitektur

```
WhatsApp → WAHA → Backend (FastAPI) ←→ PostgreSQL + Redis
                        ↓
              SSH Agent + HTTP Probe + GitHub API + Groq AI
                        ↓
              4 VPS SumoPod + 91+ GitHub Repos + Supabase
                        ↓
              React Dashboard (pcc.mshadianto.my.id)
```

Detail lengkap: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## 🚀 Quick Start

### Development (Laptop Bapak)

```bash
# Backend
cd backend
cp .env.example .env    # isi minimal GROQ_API_KEY + DATABASE_URL
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8800

# Frontend (di terminal lain)
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

### Production (VPS SumoPod 43.157.213.14)

Lihat panduan lengkap step-by-step di [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

**TL;DR:**

```bash
# Upload
rsync -avz ./ root@43.157.213.14:/opt/pcc/

# Setup
ssh root@43.157.213.14
cd /opt/pcc
cp .env.example .env && nano .env
cp backend/.env.example backend/.env && nano backend/.env
mkdir -p backend/secrets
ssh-keygen -t ed25519 -f backend/secrets/id_ed25519 -N ""

# Launch
docker compose up -d --build

# Setup WAHA (scan QR via SSH tunnel)
ssh -L 3000:127.0.0.1:3000 root@43.157.213.14
# → http://localhost:3000/dashboard → scan QR
```

## 📱 WhatsApp Commands

| Command | Fungsi |
|---------|--------|
| `/status` | Ringkasan semua proyek |
| `/status <slug>` | Detail 1 proyek |
| `/vps` | Status 4 VPS SumoPod |
| `/vps <n>` | Metrics 1 VPS (load, disk, RAM) |
| `/deploy <slug> [branch]` | Trigger deploy |
| `/restart <slug>` | Restart service |
| `/logs <slug> [lines]` | Lihat logs terakhir |
| `/incidents` | List incident terbuka |
| `/ack <id>` | Acknowledge incident |
| `/digest` | Ringkasan harian |
| `/week` | Weekly report |
| `/ai <pertanyaan>` | Tanya AI tentang portfolio |

**Natural language** juga didukung — tanpa slash akan diarahkan ke AI mode otomatis.

Contoh: `"project mana yang butuh attention minggu ini?"` → AI menjawab berdasarkan data real-time.

## 🗂️ Structure

```
pcc/
├── backend/                 # FastAPI + SSH agent + AI brain
│   ├── app/
│   │   ├── main.py          # Entry point + routes
│   │   ├── config.py        # Env loader
│   │   ├── database.py      # Async SQLAlchemy
│   │   ├── models.py        # ORM models
│   │   ├── ssh_agent.py     # asyncssh pool untuk VPS monitoring
│   │   ├── monitor.py       # Health checks + incident creation
│   │   ├── whatsapp.py      # WAHA client
│   │   ├── commands.py      # WA command router
│   │   ├── ai_brain.py      # Groq LLaMA integration
│   │   └── digest.py        # Daily/weekly reports
│   ├── schema.sql           # PostgreSQL schema + seed data
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # React + Vite + Tailwind
│   ├── src/
│   │   ├── pages/           # Overview, Projects, VPS, Incidents, AIChat, ...
│   │   ├── components/
│   │   └── lib/api.ts
│   ├── Dockerfile
│   └── nginx.conf
├── docs/
│   ├── ARCHITECTURE.md
│   └── DEPLOYMENT.md
├── docker-compose.yml       # Full stack orchestration
└── README.md
```

## 🛡️ Security

- WhatsApp whitelist (hanya `08159658833` yang bisa kirim command)
- HMAC signature verification untuk webhook (GitHub, WAHA)
- SSH keys dengan passphrase, stored sebagai Docker volume mount (read-only)
- Webhook secrets per-project (heartbeat token)
- JWT untuk dashboard auth (siap, tinggal aktifkan)
- Rate limiting via Redis (belum aktif, siap tambahkan)
- Audit log lengkap untuk semua command

## 📊 Database

11 tabel inti:
`projects` · `vps_servers` · `deployments` · `health_checks` · `incidents` · `tasks` · `commands_log` · `github_events` · `secrets` · `ai_conversations` · `notification_rules`

Seed data include 4 VPS SumoPod Bapak + 11 proyek aktif (BAYAN AI, NASAB, PadelPro, EcoChain, WaqFi, Warmindo, DAWWIN, DALIL, HEWS, TrailForge, Personal CMS).

## 🔧 Tech Stack

| Layer | Tech |
|-------|------|
| Frontend | React 18 + Vite + TypeScript + Tailwind |
| Backend | FastAPI + async SQLAlchemy + APScheduler |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| WhatsApp | WAHA (WhatsApp HTTP API) |
| SSH | asyncssh + paramiko |
| AI | Groq LLaMA 3.3 70B |
| Container | Docker Compose |
| Reverse Proxy | Nginx (via aaPanel) |

## 📄 License

Private — untuk MS Hadianto. Feel free to fork untuk internal use.

---

**Built by**: MS Hadianto (with Claude)
**Version**: 1.0.0
**Status**: Ready to deploy
