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
