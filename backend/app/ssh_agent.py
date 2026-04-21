"""
SSH Agent - eksekusi command ke VPS via SSH key.
Menggunakan asyncssh untuk concurrent monitoring dari 4 VPS.
"""
import asyncio
import asyncssh
import structlog
from dataclasses import dataclass
from typing import Optional
from .config import settings

log = structlog.get_logger()


@dataclass
class SSHResult:
    host: str
    success: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int = -1
    duration_ms: int = 0


@dataclass
class VPSMetrics:
    """Snapshot kesehatan VPS."""
    hostname: str
    ip: str
    uptime_seconds: int = 0
    load_1m: float = 0.0
    load_5m: float = 0.0
    load_15m: float = 0.0
    cpu_count: int = 0
    mem_total_mb: int = 0
    mem_used_mb: int = 0
    mem_used_pct: float = 0.0
    disk_total_gb: int = 0
    disk_used_gb: int = 0
    disk_used_pct: float = 0.0
    docker_containers: int = 0
    docker_running: int = 0
    active_services: list[str] = None
    reachable: bool = False
    error: Optional[str] = None


class SSHAgent:
    """Async SSH client pool."""

    def __init__(self, private_key_path: str, passphrase: Optional[str] = None):
        self.private_key_path = private_key_path
        self.passphrase = passphrase or None
        self._semaphore = asyncio.Semaphore(4)  # max 4 concurrent SSH

    async def run(
        self,
        host: str,
        command: str,
        username: str = "root",
        port: int = 22,
        timeout: int = 30,
    ) -> SSHResult:
        import time
        t0 = time.perf_counter()
        async with self._semaphore:
            try:
                async with asyncssh.connect(
                    host,
                    port=port,
                    username=username,
                    client_keys=[self.private_key_path],
                    passphrase=self.passphrase,
                    known_hosts=None,  # untuk production set path known_hosts
                    connect_timeout=timeout,
                ) as conn:
                    result = await asyncio.wait_for(
                        conn.run(command, check=False), timeout=timeout
                    )
                    dur = int((time.perf_counter() - t0) * 1000)
                    return SSHResult(
                        host=host,
                        success=(result.exit_status == 0),
                        stdout=str(result.stdout or ""),
                        stderr=str(result.stderr or ""),
                        exit_code=result.exit_status or 0,
                        duration_ms=dur,
                    )
            except (asyncssh.Error, asyncio.TimeoutError, OSError) as e:
                dur = int((time.perf_counter() - t0) * 1000)
                log.error("ssh_failed", host=host, error=str(e))
                return SSHResult(host=host, success=False, stderr=str(e), duration_ms=dur)

    async def gather_metrics(
        self, host: str, username: str = "root", port: int = 22
    ) -> VPSMetrics:
        """Ambil snapshot metrics lengkap dalam 1 session."""
        cmd = """
        echo '===UPTIME===' && cat /proc/uptime
        echo '===LOADAVG===' && cat /proc/loadavg
        echo '===CPU===' && nproc
        echo '===MEM===' && free -m | grep '^Mem:'
        echo '===DISK===' && df -BG / | tail -1
        echo '===DOCKER===' && docker ps --format '{{.Names}}' 2>/dev/null | wc -l
        echo '===DOCKERALL===' && docker ps -a --format '{{.Names}}' 2>/dev/null | wc -l
        echo '===SERVICES===' && systemctl list-units --type=service --state=running --no-legend --no-pager 2>/dev/null | awk '{print $1}' | head -20
        """
        result = await self.run(host, cmd, username, port)
        m = VPSMetrics(hostname=host, ip=host, reachable=result.success)
        if not result.success:
            m.error = result.stderr or "SSH failed"
            return m
        try:
            self._parse_metrics(result.stdout, m)
        except Exception as e:
            m.error = f"parse error: {e}"
            log.error("metrics_parse_failed", host=host, error=str(e))
        return m

    def _parse_metrics(self, output: str, m: VPSMetrics):
        sections = {}
        current = None
        buffer = []
        for line in output.splitlines():
            if line.startswith("===") and line.endswith("==="):
                if current:
                    sections[current] = "\n".join(buffer).strip()
                current = line.strip("= ")
                buffer = []
            else:
                buffer.append(line)
        if current:
            sections[current] = "\n".join(buffer).strip()

        if up := sections.get("UPTIME"):
            try:
                m.uptime_seconds = int(float(up.split()[0]))
            except (ValueError, IndexError):
                pass
        if la := sections.get("LOADAVG"):
            parts = la.split()
            if len(parts) >= 3:
                try:
                    m.load_1m, m.load_5m, m.load_15m = map(float, parts[:3])
                except ValueError:
                    pass
        if cpu := sections.get("CPU"):
            try:
                m.cpu_count = int(cpu.strip())
            except ValueError:
                pass
        if mem := sections.get("MEM"):
            parts = mem.split()
            if len(parts) >= 3:
                try:
                    m.mem_total_mb = int(parts[1])
                    m.mem_used_mb = int(parts[2])
                    if m.mem_total_mb > 0:
                        m.mem_used_pct = round(100 * m.mem_used_mb / m.mem_total_mb, 1)
                except ValueError:
                    pass
        if disk := sections.get("DISK"):
            parts = disk.split()
            if len(parts) >= 5:
                try:
                    m.disk_total_gb = int(parts[1].rstrip("G"))
                    m.disk_used_gb = int(parts[2].rstrip("G"))
                    m.disk_used_pct = float(parts[4].rstrip("%"))
                except ValueError:
                    pass
        if dall := sections.get("DOCKERALL"):
            try:
                m.docker_containers = int(dall.strip())
            except ValueError:
                pass
        if drun := sections.get("DOCKER"):
            try:
                m.docker_running = int(drun.strip())
            except ValueError:
                pass
        if svc := sections.get("SERVICES"):
            m.active_services = [s for s in svc.splitlines() if s.strip()]

    async def restart_service(
        self, host: str, service: str, username: str = "root"
    ) -> SSHResult:
        """Restart systemd atau docker service."""
        # Coba docker dulu (lebih umum untuk stack Pak Sopian)
        docker_check = await self.run(host, f"docker ps --filter name={service} -q", username)
        if docker_check.success and docker_check.stdout.strip():
            return await self.run(host, f"docker restart {service}", username)
        # Fallback ke systemd
        return await self.run(host, f"systemctl restart {service}", username)

    async def get_logs(
        self, host: str, service: str, lines: int = 50, username: str = "root"
    ) -> str:
        # Try docker logs
        dresult = await self.run(host, f"docker logs --tail {lines} {service} 2>&1", username)
        if dresult.success:
            return dresult.stdout
        # Try journalctl
        jresult = await self.run(
            host, f"journalctl -u {service} -n {lines} --no-pager", username
        )
        return jresult.stdout if jresult.success else f"Logs tidak ditemukan: {jresult.stderr}"


# Singleton
ssh_agent = SSHAgent(
    private_key_path=settings.ssh_private_key_path,
    passphrase=settings.ssh_private_key_passphrase,
)
