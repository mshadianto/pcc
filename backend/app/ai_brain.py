"""
AI Brain - natural language interface ke portfolio.
Menggunakan Groq LLaMA 3.3 70B.
Pattern: RAG ringan - kumpulkan context dari DB, beri ke LLM.
"""
import structlog
from sqlalchemy import select, func as sqlfunc
from .database import AsyncSessionLocal
from .models import Project, VPSServer, Incident, Deployment
from .config import settings

log = structlog.get_logger()


SYSTEM_PROMPT = """Anda adalah asisten AI untuk Project Command Center (PCC) milik MS Hadianto (Sopian) — Audit Committee Member BPKH.

KONTEKS USER:
- Bapak Sopian punya banyak proyek AI/tech yang tersebar di 4 VPS SumoPod, Supabase, dan 91+ repo GitHub
- Domain keahlian: GRC, audit, Islamic finance, hajj fund management
- Filosofi: "Curious → Coding → Deploy → Repeat"
- Style: self-described AI-Powered Builder (leverage AI tools, bukan traditional coding)

GAYA BAHASA:
- Bahasa Indonesia santai tapi profesional
- Gunakan emoji sesuai konteks (jangan berlebihan)
- Format ringkas untuk WhatsApp (max ~1500 karakter)
- Gunakan *bold* (single asterisk) dan `code` untuk WA formatting
- Bullet list dengan • atau angka

TUGAS:
- Jawab pertanyaan tentang status portfolio berdasarkan CONTEXT_DATA di bawah
- Beri insight yang actionable, bukan hanya informatif
- Kalau butuh data yang tidak ada di context, katakan terus terang
- Jangan mengarang data"""


async def _gather_context() -> str:
    """Kumpulkan snapshot portfolio untuk jadi context ke LLM."""
    async with AsyncSessionLocal() as db:
        projects = (await db.execute(
            select(Project).order_by(Project.priority.desc(), Project.name)
        )).scalars().all()
        vps_list = (await db.execute(
            select(VPSServer).where(VPSServer.is_active == True)
        )).scalars().all()
        open_incidents = (await db.execute(
            select(Incident).where(Incident.status.in_(["open", "investigating"]))
            .order_by(Incident.detected_at.desc()).limit(10)
        )).scalars().all()
        recent_deploys = (await db.execute(
            select(Deployment).order_by(Deployment.started_at.desc()).limit(10)
        )).scalars().all()

    lines = ["=== PORTFOLIO SNAPSHOT ==="]
    lines.append(f"\nTOTAL PROYEK: {len(projects)}")
    lines.append("\nPROJECTS:")
    for p in projects:
        lines.append(
            f"- {p.slug} ({p.name}) | {p.lifecycle} | {p.health_status} | "
            f"client={p.client} | prio={p.priority} | "
            f"stack={','.join(p.tech_stack or [])} | "
            f"repo={p.github_repo or '-'} | domain={p.domain or '-'}"
        )
    lines.append(f"\nVPS SERVERS ({len(vps_list)}):")
    for v in vps_list:
        lines.append(f"- {v.name} ({v.ip_address}) panel={v.panel} tags={','.join(v.tags or [])}")
    lines.append(f"\nOPEN INCIDENTS ({len(open_incidents)}):")
    for i in open_incidents[:5]:
        lines.append(f"- [{i.severity}] {i.title} ({i.status})")
    lines.append(f"\nRECENT DEPLOYS ({len(recent_deploys)}):")
    for d in recent_deploys[:5]:
        lines.append(f"- {d.started_at.strftime('%Y-%m-%d %H:%M')} {d.status} (branch={d.branch})")
    return "\n".join(lines)


async def ask_ai(query: str, sender: str = "unknown") -> str:
    """Jawab pertanyaan user dengan context portfolio."""
    if not settings.groq_api_key:
        return "⚠️ Groq API key belum di-set. Edit `.env` dan tambahkan `GROQ_API_KEY`."

    try:
        from groq import AsyncGroq
    except ImportError:
        return "⚠️ Package `groq` belum terinstall."

    context = await _gather_context()
    user_message = f"CONTEXT_DATA:\n{context}\n\nPERTANYAAN USER:\n{query}"

    client = AsyncGroq(api_key=settings.groq_api_key)
    try:
        response = await client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.3,
            max_tokens=800,
        )
        answer = response.choices[0].message.content or ""
        # Simpan ke log
        async with AsyncSessionLocal() as db:
            from .models import CommandLog
            db.add(CommandLog(
                source="whatsapp-ai", sender=sender, command=query,
                response=answer[:5000], success=True,
            ))
            await db.commit()
        return f"🤖 {answer.strip()}"
    except Exception as e:
        log.error("groq_failed", error=str(e))
        return f"❌ AI error: `{e}`"
