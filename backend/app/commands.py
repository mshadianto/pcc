"""
Command Router - parse WA message dan eksekusi command yang sesuai.
Mendukung slash commands + natural language (via AI).
"""
import re
import structlog
from typing import Optional
from sqlalchemy import select, func as sqlfunc
from .database import AsyncSessionLocal
from .models import Project, VPSServer, Incident, Deployment, CommandLog
from .ssh_agent import ssh_agent
from .whatsapp import wa_client
from .ai_brain import ask_ai

log = structlog.get_logger()


HELP_TEXT = """🎯 *PCC COMMANDS*

📊 *Status*
`/status` - ringkasan semua proyek
`/status <slug>` - detail 1 proyek
`/vps` - status 4 VPS SumoPod
`/vps <name>` - metrics 1 VPS

🚀 *Actions*
`/deploy <slug> [branch]` - trigger deploy
`/restart <slug>` - restart service
`/logs <slug> [lines]` - lihat logs

⚠️ *Incidents*
`/incidents` - list incident terbuka
`/ack <id>` - acknowledge incident

📆 *Reports*
`/digest` - ringkasan harian
`/week` - weekly report

🤖 *AI Mode*
`/ai <pertanyaan>` - tanya AI
Atau kirim pesan natural tanpa slash.

`/help` - tampilkan ini
"""


class CommandRouter:
    def __init__(self):
        self.handlers = {
            "help": self.cmd_help,
            "start": self.cmd_help,
            "status": self.cmd_status,
            "vps": self.cmd_vps,
            "deploy": self.cmd_deploy,
            "restart": self.cmd_restart,
            "logs": self.cmd_logs,
            "incidents": self.cmd_incidents,
            "ack": self.cmd_ack,
            "digest": self.cmd_digest,
            "week": self.cmd_week,
            "ai": self.cmd_ai,
        }

    async def route(self, sender: str, text: str) -> str:
        import time
        t0 = time.perf_counter()
        text = (text or "").strip()
        if not text:
            return HELP_TEXT

        # Slash command?
        if text.startswith("/"):
            parts = text[1:].split(maxsplit=1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            handler = self.handlers.get(cmd)
            if not handler:
                response = f"❓ Command `/{cmd}` tidak dikenal.\n\n{HELP_TEXT}"
            else:
                try:
                    response = await handler(sender, args)
                except Exception as e:
                    log.exception("cmd_failed", cmd=cmd)
                    response = f"❌ Error menjalankan /{cmd}:\n`{e}`"
        else:
            # Natural language → AI
            response = await self.cmd_ai(sender, text)

        # Log
        dur = int((time.perf_counter() - t0) * 1000)
        async with AsyncSessionLocal() as db:
            db.add(CommandLog(
                source="whatsapp", sender=sender, command=text,
                response=response[:5000], success=True, duration_ms=dur,
            ))
            await db.commit()
        return response

    # ═══════════ HANDLERS ═══════════

    async def cmd_help(self, sender: str, args: str) -> str:
        return HELP_TEXT

    async def cmd_status(self, sender: str, args: str) -> str:
        async with AsyncSessionLocal() as db:
            if args.strip():
                slug = args.strip().lower()
                p = (await db.execute(
                    select(Project).where(Project.slug == slug)
                )).scalar_one_or_none()
                if not p:
                    return f"❓ Proyek `{slug}` tidak ditemukan."
                emoji_map = {"healthy": "🟢", "degraded": "🟡", "down": "🔴", "unknown": "⚪"}
                e = emoji_map.get(p.health_status, "⚪")
                lines = [
                    f"{p.emoji or '📦'} *{p.name}*",
                    f"Status: {e} {p.health_status} | {p.lifecycle}",
                    f"Domain: {p.domain or '-'}",
                    f"Repo: {p.github_repo or '-'}",
                    f"Stack: {', '.join(p.tech_stack or []) or '-'}",
                    f"Last deploy: {p.last_deployed_at.strftime('%Y-%m-%d %H:%M') if p.last_deployed_at else 'never'}",
                ]
                if p.notes:
                    lines.append(f"\n_{p.notes}_")
                return "\n".join(lines)
            # Ringkasan semua
            res = await db.execute(
                select(Project).where(Project.lifecycle.in_(["prod", "staging", "dev"]))
                .order_by(Project.priority.desc(), Project.name)
            )
            projects = res.scalars().all()
        if not projects:
            return "📭 Belum ada proyek terdaftar."
        emoji_map = {"healthy": "🟢", "degraded": "🟡", "down": "🔴", "unknown": "⚪"}
        lines = [f"📊 *STATUS PORTFOLIO* ({len(projects)} proyek)\n"]
        by_lc = {}
        for p in projects:
            by_lc.setdefault(p.lifecycle, []).append(p)
        for lc in ["prod", "staging", "dev"]:
            if lc not in by_lc:
                continue
            lines.append(f"*{lc.upper()}*")
            for p in by_lc[lc]:
                e = emoji_map.get(p.health_status, "⚪")
                lines.append(f"{e} {p.emoji or ''} {p.name} `{p.slug}`")
            lines.append("")
        lines.append("_Ketik `/status <slug>` untuk detail_")
        return "\n".join(lines)

    async def cmd_vps(self, sender: str, args: str) -> str:
        async with AsyncSessionLocal() as db:
            if args.strip():
                name = args.strip().lower()
                vps = (await db.execute(
                    select(VPSServer).where(sqlfunc.lower(VPSServer.name).contains(name))
                )).scalar_one_or_none()
                if not vps:
                    return f"❓ VPS `{name}` tidak ditemukan."
                m = await ssh_agent.gather_metrics(str(vps.ip_address), vps.ssh_user, vps.ssh_port or 22)
                if not m.reachable:
                    return f"🔴 *{vps.name}* ({vps.ip_address})\nTIDAK REACHABLE\n`{m.error}`"
                up_d = m.uptime_seconds // 86400
                return (
                    f"🟢 *{vps.name}* `{vps.ip_address}`\n\n"
                    f"⏱ Uptime: {up_d} hari\n"
                    f"⚙️ Load: {m.load_1m:.2f} / {m.load_5m:.2f} / {m.load_15m:.2f}\n"
                    f"💻 CPU: {m.cpu_count} cores\n"
                    f"🧠 RAM: {m.mem_used_mb}/{m.mem_total_mb} MB ({m.mem_used_pct}%)\n"
                    f"💾 Disk: {m.disk_used_gb}/{m.disk_total_gb} GB ({m.disk_used_pct}%)\n"
                    f"🐳 Docker: {m.docker_running}/{m.docker_containers} running\n"
                    f"🔧 Services: {len(m.active_services or [])}"
                )
            # Semua VPS
            res = await db.execute(select(VPSServer).where(VPSServer.is_active == True))
            servers = res.scalars().all()
        import asyncio
        metrics = await asyncio.gather(
            *[ssh_agent.gather_metrics(str(v.ip_address), v.ssh_user, v.ssh_port or 22) for v in servers]
        )
        lines = [f"🖥 *VPS STATUS* ({len(servers)} servers)\n"]
        for v, m in zip(servers, metrics):
            if not m.reachable:
                lines.append(f"🔴 *{v.name}* `{v.ip_address}` - DOWN")
                continue
            up_d = m.uptime_seconds // 86400
            icon = "🟢" if m.disk_used_pct < 80 and m.mem_used_pct < 85 else "🟡"
            lines.append(
                f"{icon} *{v.name}* `{v.ip_address}`\n"
                f"   ↳ {up_d}d | RAM {m.mem_used_pct}% | Disk {m.disk_used_pct}% | Load {m.load_1m:.1f}"
            )
        return "\n".join(lines)

    async def cmd_deploy(self, sender: str, args: str) -> str:
        parts = args.split()
        if not parts:
            return "Usage: `/deploy <slug> [branch]`"
        slug = parts[0]
        branch = parts[1] if len(parts) > 1 else "main"
        async with AsyncSessionLocal() as db:
            p = (await db.execute(
                select(Project).where(Project.slug == slug)
            )).scalar_one_or_none()
            if not p:
                return f"❓ Proyek `{slug}` tidak ditemukan."
            if not p.vps_id:
                return f"⚠️ Proyek `{slug}` belum terhubung ke VPS."
            vps = (await db.execute(
                select(VPSServer).where(VPSServer.id == p.vps_id)
            )).scalar_one()
            d = Deployment(
                project_id=p.id, status="running", branch=branch,
                triggered_by=f"whatsapp:{sender}",
            )
            db.add(d)
            await db.commit()
            await db.refresh(d)

        # Deploy command — customizable per project
        # Default: git pull + docker compose up -d
        service = p.service_name or p.slug
        cmd = (
            f"cd /opt/apps/{p.slug} && "
            f"git fetch && git checkout {branch} && git pull && "
            f"docker compose up -d --build"
        )
        result = await ssh_agent.run(str(vps.ip_address), cmd, vps.ssh_user, timeout=300)

        async with AsyncSessionLocal() as db:
            update_data = {
                "status": "success" if result.success else "failed",
                "logs": result.stdout[:10000],
                "error_message": result.stderr[:2000] if not result.success else None,
                "duration_seconds": result.duration_ms // 1000,
            }
            from sqlalchemy import update
            await db.execute(update(Deployment).where(Deployment.id == d.id).values(**update_data))
            if result.success:
                from datetime import datetime, timezone
                await db.execute(update(Project).where(Project.id == p.id).values(
                    last_deployed_at=datetime.now(timezone.utc)
                ))
            await db.commit()

        if result.success:
            return f"✅ *Deploy {p.name}* ({branch})\nBerhasil dalam {result.duration_ms//1000}s"
        return f"❌ *Deploy {p.name}* GAGAL\n```\n{result.stderr[:500]}\n```"

    async def cmd_restart(self, sender: str, args: str) -> str:
        slug = args.strip()
        if not slug:
            return "Usage: `/restart <slug>`"
        async with AsyncSessionLocal() as db:
            p = (await db.execute(select(Project).where(Project.slug == slug))).scalar_one_or_none()
            if not p:
                return f"❓ Proyek `{slug}` tidak ditemukan."
            if not p.vps_id:
                return f"⚠️ `{slug}` tidak di VPS."
            vps = (await db.execute(select(VPSServer).where(VPSServer.id == p.vps_id))).scalar_one()
        service = p.service_name or p.slug
        r = await ssh_agent.restart_service(str(vps.ip_address), service, vps.ssh_user)
        if r.success:
            return f"🔄 *{p.name}* di-restart.\n`{r.stdout[:200]}`"
        return f"❌ Restart gagal: `{r.stderr[:300]}`"

    async def cmd_logs(self, sender: str, args: str) -> str:
        parts = args.split()
        if not parts:
            return "Usage: `/logs <slug> [lines]`"
        slug = parts[0]
        lines = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 30
        lines = min(lines, 100)
        async with AsyncSessionLocal() as db:
            p = (await db.execute(select(Project).where(Project.slug == slug))).scalar_one_or_none()
            if not p or not p.vps_id:
                return f"❓ `{slug}` tidak terhubung VPS."
            vps = (await db.execute(select(VPSServer).where(VPSServer.id == p.vps_id))).scalar_one()
        service = p.service_name or p.slug
        log_text = await ssh_agent.get_logs(str(vps.ip_address), service, lines, vps.ssh_user)
        # Truncate untuk WA (max ~4000 chars)
        if len(log_text) > 3500:
            log_text = log_text[-3500:]
        return f"📜 *{p.name}* (last {lines} lines)\n```\n{log_text}\n```"

    async def cmd_incidents(self, sender: str, args: str) -> str:
        async with AsyncSessionLocal() as db:
            res = await db.execute(
                select(Incident).where(Incident.status.in_(["open", "investigating"]))
                .order_by(Incident.severity.desc(), Incident.detected_at.desc()).limit(10)
            )
            incidents = res.scalars().all()
        if not incidents:
            return "✅ Tidak ada incident terbuka. Semua aman."
        sev = {"critical": "🚨", "high": "🔴", "medium": "🟠", "low": "🟡"}
        lines = [f"⚠️ *INCIDENTS* ({len(incidents)} terbuka)\n"]
        for i in incidents:
            lines.append(
                f"{sev.get(i.severity, '⚠️')} `{str(i.id)[:8]}` {i.title}\n"
                f"   _{i.detected_at.strftime('%d/%m %H:%M')} - {i.status}_"
            )
        return "\n\n".join(lines)

    async def cmd_ack(self, sender: str, args: str) -> str:
        inc_id_prefix = args.strip()
        if not inc_id_prefix:
            return "Usage: `/ack <incident-id>`"
        from datetime import datetime, timezone
        from sqlalchemy import cast, String, update
        async with AsyncSessionLocal() as db:
            res = await db.execute(
                select(Incident).where(cast(Incident.id, String).startswith(inc_id_prefix))
            )
            inc = res.scalar_one_or_none()
            if not inc:
                return f"❓ Incident `{inc_id_prefix}` tidak ditemukan."
            await db.execute(update(Incident).where(Incident.id == inc.id).values(
                status="acknowledged", acknowledged_at=datetime.now(timezone.utc),
            ))
            await db.commit()
        return f"✅ Incident `{str(inc.id)[:8]}` di-acknowledge.\n_{inc.title}_"

    async def cmd_digest(self, sender: str, args: str) -> str:
        from .digest import generate_daily_digest
        return await generate_daily_digest()

    async def cmd_week(self, sender: str, args: str) -> str:
        from .digest import generate_weekly_digest
        return await generate_weekly_digest()

    async def cmd_ai(self, sender: str, args: str) -> str:
        query = args.strip()
        if not query:
            return "Kirim pertanyaan, misal:\n`/ai proyek mana yang butuh attention minggu ini?`"
        return await ask_ai(query, sender)


router = CommandRouter()
