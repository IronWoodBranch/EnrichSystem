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
