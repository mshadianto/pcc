"""
WhatsApp client - komunikasi dengan WAHA (WhatsApp HTTP API).
https://waha.devlike.pro
"""
import httpx
import structlog
from typing import Optional
from .config import settings

log = structlog.get_logger()


class WhatsAppClient:
    def __init__(self):
        self.base_url = settings.waha_url.rstrip("/")
        self.api_key = settings.waha_api_key
        self.session = settings.waha_session

    @property
    def headers(self) -> dict:
        return {"Content-Type": "application/json", "X-Api-Key": self.api_key}

    def _chat_id(self, number: str) -> str:
        """Convert 6281... ke format @c.us"""
        clean = "".join(c for c in number if c.isdigit())
        if not clean.endswith("@c.us"):
            clean = f"{clean}@c.us"
        return clean

    async def send(self, to: str, text: str) -> bool:
        url = f"{self.base_url}/api/sendText"
        payload = {
            "session": self.session,
            "chatId": self._chat_id(to),
            "text": text,
        }
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.post(url, json=payload, headers=self.headers)
                if r.status_code >= 400:
                    log.error("wa_send_failed", status=r.status_code, body=r.text)
                    return False
                return True
        except Exception as e:
            log.error("wa_send_exception", error=str(e))
            return False

    async def send_to_owner(self, text: str) -> bool:
        if not settings.wa_owner_number:
            return False
        return await self.send(settings.wa_owner_number, text)

    async def get_session_status(self) -> dict:
        url = f"{self.base_url}/api/sessions/{self.session}"
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(url, headers=self.headers)
                return r.json() if r.status_code == 200 else {"status": "error"}
        except Exception as e:
            return {"status": "error", "error": str(e)}


wa_client = WhatsAppClient()


def is_allowed_sender(sender: str) -> bool:
    """Cek apakah nomor WA ada di whitelist."""
    clean = "".join(c for c in sender if c.isdigit())
    allowed = [n.strip() for n in settings.wa_allowed_list]
    return any(clean.endswith(a) or a.endswith(clean) for a in allowed)
