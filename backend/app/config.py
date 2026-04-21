"""PCC Config - loads env vars with pydantic-settings."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    # App
    app_name: str = "Project Command Center"
    app_env: str = "development"
    app_secret_key: str = "change-me"
    app_timezone: str = "Asia/Jakarta"
    app_port: int = 8800

    # Database
    database_url: str

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080

    # WhatsApp
    wa_allowed_senders: str = ""
    wa_owner_number: str = ""
    waha_url: str = "http://localhost:3000"
    waha_api_key: str = ""
    waha_session: str = "default"
    waha_webhook_secret: str = ""

    # GitHub
    github_token: str = ""
    github_username: str = "mshadianto"
    github_webhook_secret: str = ""

    # Supabase
    supabase_org_id: str = ""
    supabase_access_token: str = ""
    supabase_management_url: str = "https://api.supabase.com/v1"

    # Groq
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Cloudflare
    cloudflare_api_token: str = ""
    cloudflare_account_id: str = ""
    cloudflare_zone_id: str = ""

    # SSH
    ssh_private_key_path: str = "/app/secrets/id_ed25519"
    ssh_private_key_passphrase: str = ""
    ssh_known_hosts_path: str = ""

    # Vault
    vault_encryption_key: str = ""

    # Intervals
    health_check_interval: int = 300
    ssh_poll_interval: int = 600
    github_sync_interval: int = 1800

    @property
    def wa_allowed_list(self) -> list[str]:
        return [n.strip() for n in self.wa_allowed_senders.split(",") if n.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
