"""Centralised settings loaded from backend/.env"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Supabase
    supabase_url: str = ""
    supabase_service_key: str = ""

    # AI (Phase 2)
    mistral_api_key: str = ""
    ai_free_queries_per_day: int = 5

    # App
    allowed_origins: str = "http://localhost:5173"
    environment: str = "development"

    # Curators who may add media links. Comma-separated emails.
    #
    # An env var rather than a database role: the list is tiny, changes rarely,
    # and keeping it out of the database means a write to `users` can never
    # escalate someone to curator. The email is taken from the validated
    # Supabase token, never from the request body.
    admin_emails: str = ""

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_key)

    @property
    def admins(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
