"""SQLAlchemy ORM Models - mirror dari schema.sql."""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4
from sqlalchemy import (
    Column, String, Integer, Boolean, Text, DateTime, ForeignKey,
    Enum as SAEnum, BigInteger, Numeric, ARRAY, JSON,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, INET
from sqlalchemy.sql import func
from .database import Base


# ───────── VPS ─────────
class VPSServer(Base):
    __tablename__ = "vps_servers"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), unique=True, nullable=False)
    ip_address = Column(INET, unique=True, nullable=False)
    hostname = Column(String(255))
    ssh_port = Column(Integer, default=22)
    ssh_user = Column(String(50), default="root")
    provider = Column(String(50), default="sumopod")
    location = Column(String(100))
    os = Column(String(100))
    specs = Column(JSONB, default={})
    panel = Column(String(50))
    tags = Column(ARRAY(String), default=[])
    notes = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


# ───────── PROJECT ─────────
class Project(Base):
    __tablename__ = "projects"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    slug = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    emoji = Column(String(10))
    category = Column(String(50))
    client = Column(String(100))
    lifecycle = Column(String(20), default="dev")
    priority = Column(String(20), default="medium")
    tech_stack = Column(ARRAY(String), default=[])
    framework = Column(String(100))
    runtime = Column(String(100))
    vps_id = Column(PGUUID(as_uuid=True), ForeignKey("vps_servers.id"))
    deployment_type = Column(String(50))
    service_name = Column(String(100))
    port = Column(Integer)
    domain = Column(String(255))
    github_repo = Column(String(200))
    github_url = Column(String(500))
    default_branch = Column(String(50), default="main")
    last_commit_sha = Column(String(40))
    last_commit_at = Column(DateTime(timezone=True))
    supabase_project_ref = Column(String(50))
    health_status = Column(String(20), default="unknown")
    health_check_url = Column(String(500))
    health_check_method = Column(String(10), default="GET")
    health_last_checked = Column(DateTime(timezone=True))
    uptime_percentage = Column(Numeric(5, 2))
    tags = Column(ARRAY(String), default=[])
    notes = Column(Text)
    documentation_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())
    last_deployed_at = Column(DateTime(timezone=True))


# ───────── DEPLOYMENT ─────────
class Deployment(Base):
    __tablename__ = "deployments"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(PGUUID(as_uuid=True), ForeignKey("projects.id"))
    status = Column(String(20), default="pending")
    branch = Column(String(100))
    commit_sha = Column(String(40))
    commit_message = Column(Text)
    triggered_by = Column(String(100))
    duration_seconds = Column(Integer)
    logs = Column(Text)
    error_message = Column(Text)
    rollback_of = Column(PGUUID(as_uuid=True), ForeignKey("deployments.id"))
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    finished_at = Column(DateTime(timezone=True))


# ───────── HEALTH CHECK ─────────
class HealthCheck(Base):
    __tablename__ = "health_checks"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(PGUUID(as_uuid=True), ForeignKey("projects.id"))
    vps_id = Column(PGUUID(as_uuid=True), ForeignKey("vps_servers.id"))
    check_type = Column(String(20))
    status = Column(String(20))
    response_time_ms = Column(Integer)
    http_status_code = Column(Integer)
    metrics = Column(JSONB, default={})
    error_message = Column(Text)
    checked_at = Column(DateTime(timezone=True), server_default=func.now())


# ───────── INCIDENT ─────────
class Incident(Base):
    __tablename__ = "incidents"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(PGUUID(as_uuid=True), ForeignKey("projects.id"))
    vps_id = Column(PGUUID(as_uuid=True), ForeignKey("vps_servers.id"))
    title = Column(String(300), nullable=False)
    description = Column(Text)
    severity = Column(String(20), default="medium")
    status = Column(String(20), default="open")
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    acknowledged_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))
    resolution_notes = Column(Text)
    notification_sent = Column(Boolean, default=False)


# ───────── TASK ─────────
class Task(Base):
    __tablename__ = "tasks"
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(PGUUID(as_uuid=True), ForeignKey("projects.id"))
    title = Column(String(500), nullable=False)
    description = Column(Text)
    status = Column(String(20), default="todo")
    priority = Column(String(20), default="medium")
    due_date = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    tags = Column(ARRAY(String), default=[])
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


# ───────── COMMAND LOG ─────────
class CommandLog(Base):
    __tablename__ = "commands_log"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source = Column(String(20))
    sender = Column(String(100))
    command = Column(Text)
    parsed_intent = Column(JSONB)
    response = Column(Text)
    success = Column(Boolean)
    duration_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ───────── GITHUB EVENT ─────────
class GitHubEvent(Base):
    __tablename__ = "github_events"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(PGUUID(as_uuid=True), ForeignKey("projects.id"))
    event_type = Column(String(50))
    repo = Column(String(200))
    branch = Column(String(100))
    actor = Column(String(100))
    commit_sha = Column(String(40))
    commit_message = Column(Text)
    payload = Column(JSONB)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
