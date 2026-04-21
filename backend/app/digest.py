"""
Digest - generate daily & weekly report, dikirim via WhatsApp.
Jadwal default: daily jam 07:00 WIB (00:00 UTC).
"""
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func as sqlfunc, and_
from .database import AsyncSessionLocal
from .models import Project, VPSServer, Incident, Deployment, HealthCheck
from .whatsapp import wa_client
from .config import settings


async def generate_daily_digest() -> str:
    today = datetime.now(timezone.utc)
    yesterday = today - timedelta(days=1)

    async with AsyncSessionLocal() as db:
        projects = (await db.execute(select(Project))).scalars().all()
        vps_list = (await db.execute(select(VPSServer).where(VPSServer.is_active == True))).scalars().all()

        # Count incidents dalam 24h
        inc_count = (await db.execute(
            select(sqlfunc.count(Incident.id)).where(Incident.detected_at >= yesterday)
        )).scalar() or 0
        open_inc = (await db.execute(
            select(sqlfunc.count(Incident.id)).where(Incident.status.in_(["open", "investigating"]))
        )).scalar() or 0

        # Deploys dalam 24h
        dep_ok = (await db.execute(
            select(sqlfunc.count(Deployment.id)).where(
                and_(Deployment.started_at >= yesterday, Deployment.status == "success")
            )
        )).scalar() or 0
        dep_fail = (await db.execute(
            select(sqlfunc.count(Deployment.id)).where(
                and_(Deployment.started_at >= yesterday, Deployment.status == "failed")
            )
        )).scalar() or 0

    # Hitung health distribution
    h_count = {"healthy": 0, "degraded": 0, "down": 0, "unknown": 0}
    for p in projects:
        h_count[p.health_status or "unknown"] = h_count.get(p.health_status or "unknown", 0) + 1

    date_str = today.strftime("%A, %d %B %Y")
    lines = [
        f"☀️ *DAILY DIGEST - PCC*",
        f"_{date_str}_",
        "",
        f"📦 *Portfolio*: {len(projects)} proyek",
        f"   🟢 {h_count['healthy']} healthy",
        f"   🟡 {h_count['degraded']} degraded",
        f"   🔴 {h_count['down']} down",
        f"   ⚪ {h_count['unknown']} unknown",
        "",
        f"🖥 *VPS*: {len(vps_list)} servers",
        "",
        f"📊 *24 Jam Terakhir*",
        f"   🚀 Deploy sukses: {dep_ok}",
        f"   ❌ Deploy gagal: {dep_fail}",
        f"   ⚠️ Incident baru: {inc_count}",
        f"   🔓 Incident terbuka: {open_inc}",
        "",
        f"_Ketik `/status` untuk detail, `/ai` untuk tanya_",
    ]
    return "\n".join(lines)


async def generate_weekly_digest() -> str:
    today = datetime.now(timezone.utc)
    week_ago = today - timedelta(days=7)

    async with AsyncSessionLocal() as db:
        # Most active projects (by deployments)
        top = await db.execute(
            select(Project.name, Project.emoji, sqlfunc.count(Deployment.id).label("dc"))
            .join(Deployment, Deployment.project_id == Project.id)
            .where(Deployment.started_at >= week_ago)
            .group_by(Project.id, Project.name, Project.emoji)
            .order_by(sqlfunc.count(Deployment.id).desc())
            .limit(5)
        )
        top_projects = top.all()

        dep_total = (await db.execute(
            select(sqlfunc.count(Deployment.id)).where(Deployment.started_at >= week_ago)
        )).scalar() or 0

        inc_total = (await db.execute(
            select(sqlfunc.count(Incident.id)).where(Incident.detected_at >= week_ago)
        )).scalar() or 0

    lines = [
        f"📅 *WEEKLY DIGEST - PCC*",
        f"_{week_ago.strftime('%d %b')} - {today.strftime('%d %b %Y')}_",
        "",
        f"🚀 *{dep_total} deployments* minggu ini",
        f"⚠️ *{inc_total} incidents* terdeteksi",
        "",
        "*Top Active Projects:*",
    ]
    if top_projects:
        for name, emoji, count in top_projects:
            lines.append(f"   {emoji or '📦'} {name}: {count} deploys")
    else:
        lines.append("   _Belum ada deployment minggu ini_")
    lines.append("")
    lines.append("_Keep building! Curious → Coding → Deploy → Repeat_ 🚀")
    return "\n".join(lines)


async def send_daily_digest_to_owner():
    msg = await generate_daily_digest()
    if settings.wa_owner_number:
        await wa_client.send(settings.wa_owner_number, msg)
