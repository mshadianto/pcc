"""
Health Monitor - jalan di background dengan APScheduler.
Cek semua VPS dan project HTTP endpoints secara periodik.
"""
import asyncio
import httpx
import structlog
from datetime import datetime, timezone
from sqlalchemy import select, update
from .database import AsyncSessionLocal
from .models import VPSServer, Project, HealthCheck, Incident
from .ssh_agent import ssh_agent
from .whatsapp import wa_client
from .config import settings

log = structlog.get_logger()


async def check_vps(vps: VPSServer) -> dict:
    """Cek 1 VPS via SSH."""
    metrics = await ssh_agent.gather_metrics(
        host=str(vps.ip_address), username=vps.ssh_user, port=vps.ssh_port or 22
    )
    status = "healthy"
    if not metrics.reachable:
        status = "down"
    elif metrics.disk_used_pct > 90 or metrics.mem_used_pct > 95:
        status = "degraded"

    async with AsyncSessionLocal() as db:
        hc = HealthCheck(
            vps_id=vps.id,
            check_type="ssh",
            status=status,
            metrics={
                "uptime_s": metrics.uptime_seconds,
                "load_1m": metrics.load_1m,
                "cpu_count": metrics.cpu_count,
                "mem_used_pct": metrics.mem_used_pct,
                "disk_used_pct": metrics.disk_used_pct,
                "docker_running": metrics.docker_running,
                "services_count": len(metrics.active_services or []),
            },
            error_message=metrics.error,
        )
        db.add(hc)
        await db.commit()

    # Buat incident kalau down
    if status == "down":
        await create_incident(
            vps_id=vps.id,
            title=f"VPS {vps.name} tidak merespons SSH",
            description=f"IP {vps.ip_address}: {metrics.error}",
            severity="high",
        )
    elif status == "degraded":
        desc = f"Disk: {metrics.disk_used_pct}% | RAM: {metrics.mem_used_pct}%"
        await create_incident(
            vps_id=vps.id,
            title=f"VPS {vps.name} degraded",
            description=desc,
            severity="medium",
        )

    return {
        "vps": vps.name,
        "status": status,
        "metrics": metrics.__dict__,
    }


async def check_project_http(project: Project) -> dict:
    """HTTP probe project."""
    if not project.health_check_url:
        return {"slug": project.slug, "skipped": True}

    import time
    t0 = time.perf_counter()
    status = "unknown"
    code = None
    err = None
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            r = await client.request(project.health_check_method or "GET", project.health_check_url)
            code = r.status_code
            status = "healthy" if 200 <= r.status_code < 400 else "degraded"
    except Exception as e:
        status = "down"
        err = str(e)[:300]

    dur = int((time.perf_counter() - t0) * 1000)

    async with AsyncSessionLocal() as db:
        db.add(HealthCheck(
            project_id=project.id, check_type="http",
            status=status, response_time_ms=dur, http_status_code=code,
            error_message=err,
        ))
        await db.execute(
            update(Project)
            .where(Project.id == project.id)
            .values(health_status=status, health_last_checked=datetime.now(timezone.utc))
        )
        await db.commit()

    if status == "down":
        await create_incident(
            project_id=project.id,
            title=f"{project.name} tidak accessible",
            description=err or f"HTTP {code}",
            severity="high",
        )

    return {"slug": project.slug, "status": status, "code": code, "ms": dur}


async def create_incident(
    title: str,
    description: str = "",
    severity: str = "medium",
    project_id=None,
    vps_id=None,
    notify: bool = True,
):
    """Buat incident baru dan kirim WA notif (kalau belum ada incident terbuka serupa)."""
    async with AsyncSessionLocal() as db:
        # Cek duplicate: incident terbuka dengan title sama dalam 1 jam
        stmt = select(Incident).where(
            Incident.title == title,
            Incident.status.in_(["open", "investigating", "acknowledged"]),
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing:
            return existing

        inc = Incident(
            title=title,
            description=description,
            severity=severity,
            project_id=project_id,
            vps_id=vps_id,
        )
        db.add(inc)
        await db.commit()
        await db.refresh(inc)

    if notify and settings.wa_owner_number:
        emoji = {"low": "🟡", "medium": "🟠", "high": "🔴", "critical": "🚨"}.get(severity, "⚠️")
        msg = f"{emoji} *INCIDENT - {severity.upper()}*\n\n{title}\n\n{description}\n\n_Reply /ack {str(inc.id)[:8]} untuk acknowledge_"
        try:
            await wa_client.send(settings.wa_owner_number, msg)
        except Exception as e:
            log.error("wa_notify_failed", error=str(e))

    return inc


async def monitor_all_vps():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(VPSServer).where(VPSServer.is_active == True))
        servers = result.scalars().all()
    results = await asyncio.gather(*[check_vps(s) for s in servers], return_exceptions=True)
    log.info("vps_monitor_cycle", count=len(results))


async def monitor_all_projects():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Project).where(Project.lifecycle.in_(["prod", "staging"]))
        )
        projects = result.scalars().all()
    results = await asyncio.gather(
        *[check_project_http(p) for p in projects if p.health_check_url],
        return_exceptions=True,
    )
    log.info("project_monitor_cycle", count=len(results))
