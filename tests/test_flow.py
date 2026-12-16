import json
from uuid import uuid4
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.schema import CreateSchema, DropSchema

from lifeagent.ai import extract, feedback
from lifeagent.config import Settings
from lifeagent.db import create_database_engine, entries, reports
from lifeagent.llm import MockClient, Ollama
from lifeagent.main import create_app
from lifeagent.schemas import Input


def transport(fn):
    def dispatch(req):
        if req.url.path == "/api/show":
            return httpx.Response(200, json={"details": {"family": "fictional"}})
        return fn(req)

    return Ollama(
        Settings(_env_file=None, ollama_model="fictional"),
        httpx.MockTransport(dispatch),
    )


def test_protocol():
    def respond(req):
        body = json.loads(req.content)
        assert req.url.path == "/api/chat"
        assert body["model"] == "fictional" and not body["stream"]
        assert body["format"]["title"] == "Extraction"
        assert "虚构" in body["messages"][1]["content"]
        return httpx.Response(200, text=MockClient().chat([], body["format"]))

    result, trace = extract(
        transport(respond), Input(text="虚构阅读", day=date.today())
    )
    assert result["items"][0]["minutes"] == 20
    assert trace["raw"] and not trace["error"]


@pytest.mark.parametrize("url", ["https://example.com", "http://192.168.0.2"])
def test_local_only(url):
    with pytest.raises(ValueError):
        Ollama(Settings(_env_file=None, ollama_base_url=url))


@pytest.mark.parametrize(
    "content",
    [
        "{}",
        '{"items":[{"category":"工作","description":"测试","minutes":-1}]}',
        '{"items":[{"category":"工作","description":"测试","minutes":"30"}]}',
    ],
)
def test_invalid_output(content):
    client = transport(
        lambda r: httpx.Response(200, json={"message": {"content": content}})
    )
    result, trace = extract(client, Input(text="虚构", day=date.today()))
    assert result is None and trace["error"] == "validation"


def test_context():
    facts = {"totals": {"阅读": {"minutes": 13}}}

    def respond(request):
        messages = json.loads(request.content)["messages"]
        assert json.loads(messages[-1]["content"]) == facts
        answer = dict(focus="睡眠", constraint="身体状态", action="预留休息时间")
        return httpx.Response(200, json={"message": {"content": json.dumps(answer)}})

    assert feedback(transport(respond), facts)[1]["error"] == "validation"


@pytest.fixture
def engine():
    # A unique schema with no public fallback, even when a migration fails.
    admin = create_database_engine(Settings())
    schema = "test_" + uuid4().hex
    with admin.begin() as conn:
        conn.execute(CreateSchema(schema))
    db = create_engine(
        admin.url, connect_args={"options": f"-csearch_path={schema}"}, hide_parameters=True
    )
    try:
        config = Config("alembic.ini")
        config.attributes["engine"] = db
        command.upgrade(config, "head")
        yield db
    finally:
        db.dispose()
        with admin.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))
        admin.dispose()


def test_journal(engine):
    c = TestClient(create_app(engine, MockClient()))
    day = "2026-01-04"
    route = "/api/stats?day=" + day
    draft = c.post("/api/entries", json=dict(day=day, text="虚构阅读")).json()
    assert not c.get(route).json()["totals"]
    key = "/api/entries/" + draft["id"]
    items = draft["items"] + [
        dict(category="工作", description="虚构会议", minutes=None)
    ]
    data = dict(day=day, items=items, version=draft["version"])
    assert c.put(key, json=data).status_code == 200
    assert c.put(key, json=data).status_code == 409
    data["version"] += 1
    items[0]["minutes"] = 30
    saved = c.put(key, json=data).json()
    assert (
        c.get("/api/entries?start=2026-01-04&end=2026-01-04").json()[0]["items"]
        == items
    )
    assert c.get(route).json()["totals"]["工作"]["unknown"] == 1
    assert c.put("/api/goals", json=dict(category="阅读", target=60)).is_success
    week = c.get(route + "&weekly=true").json()
    assert week["start"] == "2025-12-29" and week["goals"]["阅读"]["percent"] == 50
    assert not c.get("/api/stats?day=2026-01-05&weekly=true").json()["totals"]
    response = c.post("/api/feedback?day=" + day + "&weekly=true").json()
    assert response["facts"] == week and response["advice"]
    with engine.connect() as conn:
        assert conn.scalar(
            select(reports.c.trace).where(reports.c.id == response["id"])
        )["raw"]
    assert c.delete("/api/goals/阅读").is_success
    assert c.delete(key + "?version=" + str(saved["version"])).is_success
    assert not c.get(route).json()["totals"]


def test_timeout_manual_recovery(engine):
    def timeout(req):
        raise httpx.ReadTimeout("test")

    c = TestClient(create_app(engine, transport(timeout)))
    draft = c.post("/api/entries", json=dict(day="2025-05-05", text="虚构运动")).json()
    assert draft["error"] == "timeout"
    with engine.connect() as conn:
        trace = conn.scalar(select(entries.c.trace).where(entries.c.id == draft["id"]))
        assert trace["elapsed_ms"] >= 0
    key = "/api/entries/" + draft["id"]
    data = dict(
        version=draft["version"],
        day=draft["day"],
        items=[dict(category="运动", description="散步", minutes=None)],
    )
    assert c.put(key, json=data).json()["confirmed"]
    assert c.post("/api/feedback?day=2025-05-05").json()["error"] == "timeout"
    assert c.delete(key + "?version=2").is_success


def test_remote_alias_never_receives_text():
    def remote(req):
        assert req.url.path == "/api/show"
        assert list(json.loads(req.content)) == ["model"]
        return httpx.Response(200, json={"remote_host": "https://example.com"})

    client = Ollama(
        Settings(_env_file=None, ollama_model="alias"), httpx.MockTransport(remote)
    )
    assert extract(client, Input(day=date.today(), text="虚构"))[0] is None
