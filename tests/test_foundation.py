import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from lifeagent.config import Settings
from lifeagent.db import create_database_engine
from lifeagent.main import create_app


def test_app_contract():
    with TestClient(create_app()) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert "/health" in client.get("/openapi.json").json()["paths"]


def test_model_is_configurable(monkeypatch):
    monkeypatch.setenv("LIFEAGENT_OLLAMA_MODEL", "fictional-test-model")
    assert Settings(_env_file=None).ollama_model == "fictional-test-model"


def test_private_host(monkeypatch):
    from lifeagent.config import get_settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None, tailscale_ip="0.0.0.0")
    monkeypatch.setenv("LIFEAGENT_TAILSCALE_IP", "100.90.80.70")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as client:
            for host, code in [("100.90.80.70:8008", 200), ("100.90.80.71", 400),
                               ("192.168.1.10", 400), ("127.0.0.1", 200)]:
                assert client.get("/health", headers={"Host": host}).status_code == code
    finally:
        get_settings.cache_clear()


def test_unknown_timezone_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, timezone="fictional/unknown")


def test_missing_database_fails_explicitly():
    with pytest.raises(RuntimeError, match="LIFEAGENT_DATABASE_URL"):
        create_database_engine(Settings(_env_file=None, database_url=None))


def test_reject_non_postgres_url():
    with pytest.raises(ValueError, match="PostgreSQL"):
        create_database_engine(Settings(_env_file=None, database_url="sqlite:///unused.db"))


def test_postgres_password_preserves_special_characters():
    settings = Settings(
        _env_file=None,
        database_url="postgresql://lifeagent@127.0.0.1/lifeagent",
        postgres_password="fictional@:/#%",
    )
    engine = create_database_engine(settings)
    assert engine.url.drivername == "postgresql+psycopg"
    assert engine.url.password == "fictional@:/#%"
    assert "fictional" not in str(engine.url)
