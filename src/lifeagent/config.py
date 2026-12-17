from functools import lru_cache
from ipaddress import IPv4Address, IPv4Network
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LIFEAGENT_", env_file=".env", extra="ignore"
    )
    database_url: SecretStr | None = SecretStr(
        "postgresql+psycopg://lifeagent@127.0.0.1:5432/lifeagent"
    )
    postgres_password: SecretStr | None = None
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"
    mock: bool = False
    tailscale_ip: IPv4Address | None = None
    timezone: str = "Asia/Tokyo"

    @field_validator("tailscale_ip")
    @classmethod
    def private_address(cls, value):
        if value is not None and value not in IPv4Network("100.64.0.0/10"):
            raise ValueError("Expected a Tailscale IPv4 address")
        return value

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Unknown IANA timezone") from exc
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
