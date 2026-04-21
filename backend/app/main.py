"""
PCC Backend - FastAPI main app.
Entry point untuk API, webhooks, dan background scheduler.
"""
import asyncio
import hmac
import hashlib
import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Depends, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func as sqlfunc
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from .config import settings
from .database import get_db, AsyncSessionLocal
from .models import Project, VPSServer, Incident, Deployment, HealthCheck
from .whatsapp import wa_client, is_allowed_sender
from .commands import router as cmd_router
from .monitor import monitor_all_vps, monitor_all_projects
from .digest import send_daily_digest_to_owner

log = structlog.get_logger()
scheduler: AsyncIOScheduler | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown."""
    global scheduler
    log.info("pcc_starting", env=settings.app_env)

    scheduler = AsyncIOScheduler(timezone="UTC")
    # VPS monitoring tiap 5 menit
    scheduler.add_job(
        monitor_all_vps, IntervalTrigger(seconds=settings.ssh_poll_interval),
        id="vps_monitor", replace_existing=True, max_instances=1,
    )
    # HTTP project monitoring tiap 5 menit
    scheduler.add_job(
        monitor_all_projects, IntervalTrigger(seconds=settings.health_check_interval),
        id="project_monitor", replace_existing=True, max_instances=1,
    )
    # Daily digest 00:00 UTC (07:00 WIB)
    scheduler.add_job(
        send_daily_digest_to_owner, CronTrigger(hour=0, minute=0),
        id="daily_digest", replace_existing=True,
    )
    scheduler.start()
    log.info("scheduler_started")
    yield
    if scheduler:
        scheduler.shutdown(wait=False)
    log.info("pcc_stopped")


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # production: ganti dengan domain dashboard
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════ HEALTH ═══════════════════
@app.get("/")
async def root():
    return {"name": settings.app_name, "status": "running"}


@app.get("/health")
async def health():
    return {"status": "ok"}


# ═══════════════════ PROJECTS API ═══════════════════
@app.get("/api/projects")
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).order_by(Project.priority.desc(), Project.name))
    projects = result.scalars().all()
    return [_project_to_dict(p) for p in projects]


@app.get("/api/projects/{slug}")
async def get_project(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.slug == slug))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Project not found")
    return _project_to_dict(p)


def _project_to_dict(p: Project) -> dict:
    return {
        "id": str(p.id), "slug": p.slug, "name": p.name, "emoji": p.emoji,
        "description": p.description, "category": p.category, "client": p.client,
        "lifecycle": p.lifecycle, "priority": p.priority,
        "tech_stack": list(p.tech_stack or []), "framework": p.framework,
        "domain": p.domain, "github_repo": p.github_repo,
        "health_status": p.health_status,
        "health_last_checked": p.health_last_checked.isoformat() if p.health_last_checked else None,
        "last_deployed_at": p.last_deployed_at.isoformat() if p.last_deployed_at else None,
        "uptime_percentage": float(p.uptime_percentage) if p.uptime_percentage else None,
        "vps_id": str(p.vps_id) if p.vps_id else None,
        "tags": list(p.tags or []),
        "notes": p.notes,
    }


@app.get("/api/vps")
async def list_vps(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(VPSServer).where(VPSServer.is_active == True))
    return [
        {
            "id": str(v.id), "name": v.name, "ip": str(v.ip_address),
            "hostname": v.hostname, "provider": v.provider, "panel": v.panel,
            "tags": list(v.tags or []), "notes": v.notes,
        }
        for v in result.scalars().all()
    ]


@app.get("/api/incidents")
async def list_incidents(
    status: str = Query("open"),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Incident)
    if status != "all":
        stmt = stmt.where(Incident.status == status)
    stmt = stmt.order_by(Incident.detected_at.desc()).limit(50)
    result = await db.execute(stmt)
    return [
        {
            "id": str(i.id), "title": i.title, "description": i.description,
            "severity": i.severity, "status": i.status,
            "detected_at": i.detected_at.isoformat() if i.detected_at else None,
            "project_id": str(i.project_id) if i.project_id else None,
            "vps_id": str(i.vps_id) if i.vps_id else None,
        }
        for i in result.scalars().all()
    ]


@app.get("/api/dashboard/summary")
async def dashboard_summary(db: AsyncSession = Depends(get_db)):
    projects = (await db.execute(select(Project))).scalars().all()
    vps_list = (await db.execute(select(VPSServer).where(VPSServer.is_active == True))).scalars().all()
    open_inc = (await db.execute(
        select(sqlfunc.count(Incident.id)).where(Incident.status.in_(["open", "investigating"]))
    )).scalar() or 0

    h_dist = {"healthy": 0, "degraded": 0, "down": 0, "unknown": 0}
    for p in projects:
        h_dist[p.health_status or "unknown"] = h_dist.get(p.health_status or "unknown", 0) + 1

    lc_dist = {}
    for p in projects:
        lc_dist[p.lifecycle or "unknown"] = lc_dist.get(p.lifecycle or "unknown", 0) + 1

    return {
        "total_projects": len(projects),
        "total_vps": len(vps_list),
        "open_incidents": open_inc,
        "health_distribution": h_dist,
        "lifecycle_distribution": lc_dist,
    }


# ═══════════════════ WAHA WEBHOOK ═══════════════════
@app.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request):
    """
    Endpoint yang di-call WAHA saat ada pesan masuk.
    WAHA payload format:
    {
      "event": "message",
      "session": "default",
      "payload": {"from": "628...@c.us", "body": "text", "fromMe": false, ...}
    }
    """
    # Verify secret (optional tapi recommended)
    expected = settings.waha_webhook_secret
    if expected:
        got = request.headers.get("X-Webhook-Hmac") or request.headers.get("x-hmac")
        body_bytes = await request.body()
        computed = hmac.new(expected.encode(), body_bytes, hashlib.sha512).hexdigest()
        if got and not hmac.compare_digest(got, computed):
            raise HTTPException(401, "Invalid webhook signature")

    try:
        data = await request.json()
    except Exception:
        raise HTTPException(400, "Invalid JSON")

    if data.get("event") != "message":
        return {"ignored": True}

    payload = data.get("payload", {})
    if payload.get("fromMe"):
        return {"ignored": "own"}

    sender = payload.get("from", "").replace("@c.us", "")
    body = payload.get("body", "")
    if not sender or not body:
        return {"ignored": "empty"}

    if not is_allowed_sender(sender):
        log.warning("wa_unauthorized", sender=sender)
        return {"ignored": "unauthorized"}

    # Route command async
    response_text = await cmd_router.route(sender, body)
    await wa_client.send(sender, response_text)
    return {"ok": True}


# ═══════════════════ GITHUB WEBHOOK ═══════════════════
@app.post("/webhooks/github")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(None),
    x_hub_signature_256: str = Header(None),
):
    body_bytes = await request.body()

    # Verify HMAC signature
    secret = settings.github_webhook_secret
    if secret and x_hub_signature_256:
        mac = hmac.new(secret.encode(), body_bytes, hashlib.sha256)
        expected = f"sha256={mac.hexdigest()}"
        if not hmac.compare_digest(expected, x_hub_signature_256):
            raise HTTPException(401, "Invalid signature")

    try:
        data = await request.json()
    except Exception:
        raise HTTPException(400, "Invalid JSON")

    if x_github_event == "push":
        repo_full = data.get("repository", {}).get("full_name", "")
        branch = data.get("ref", "").replace("refs/heads/", "")
        commits = data.get("commits", [])
        head = data.get("head_commit", {})
        actor = data.get("pusher", {}).get("name", "unknown")

        async with AsyncSessionLocal() as db:
            p = (await db.execute(
                select(Project).where(Project.github_repo == repo_full)
            )).scalar_one_or_none()
            if p:
                from sqlalchemy import update
                from datetime import datetime, timezone
                await db.execute(update(Project).where(Project.id == p.id).values(
                    last_commit_sha=head.get("id", "")[:40],
                    last_commit_at=datetime.now(timezone.utc),
                ))
                await db.commit()
                # Notif ke owner
                if len(commits) > 0:
                    msg = (
                        f"📥 *{p.name}* - push ke `{branch}`\n"
                        f"by {actor}: {head.get('message', '')[:100]}\n"
                        f"Commits: {len(commits)}"
                    )
                    await wa_client.send_to_owner(msg)
    return {"ok": True, "event": x_github_event}


# ═══════════════════ APP HEARTBEAT (self-report) ═══════════════════
@app.post("/webhooks/heartbeat/{project_slug}")
async def heartbeat(
    project_slug: str, request: Request,
    x_heartbeat_token: str = Header(None),
):
    """
    Endpoint untuk aplikasi-aplikasi Pak Sopian self-report kesehatannya.
    Setiap aplikasi dikasih token unik, dan cronjob/service di aplikasi itu
    kirim POST ke sini tiap 1 menit.
    """
    async with AsyncSessionLocal() as db:
        p = (await db.execute(
            select(Project).where(Project.slug == project_slug)
        )).scalar_one_or_none()
        if not p:
            raise HTTPException(404, "Project not found")
        # Token verification — disini simplified, production: store token per project
        payload = await request.json() if await request.body() else {}
        from datetime import datetime, timezone
        from sqlalchemy import update
        await db.execute(update(Project).where(Project.id == p.id).values(
            health_status="healthy",
            health_last_checked=datetime.now(timezone.utc),
        ))
        db.add(HealthCheck(
            project_id=p.id, check_type="webhook", status="healthy",
            metrics=payload if isinstance(payload, dict) else {},
        ))
        await db.commit()
    return {"ok": True}


# ═══════════════════ MANUAL TRIGGERS ═══════════════════
@app.post("/api/admin/monitor-now")
async def admin_monitor_now():
    await asyncio.gather(monitor_all_vps(), monitor_all_projects())
    return {"ok": True}


@app.post("/api/admin/digest-now")
async def admin_digest_now():
    await send_daily_digest_to_owner()
    return {"ok": True}


# ═══════════════════ AI ENDPOINT ═══════════════════
@app.post("/api/ai/ask")
async def api_ai_ask(request: Request):
    from .ai_brain import ask_ai
    body = await request.json()
    query = body.get("query", "").strip()
    if not query:
        raise HTTPException(400, "Empty query")
    response = await ask_ai(query, sender=body.get("sender", "web"))
    return {"response": response}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app", host="0.0.0.0", port=settings.app_port,
        reload=(settings.app_env == "development"),
    )
