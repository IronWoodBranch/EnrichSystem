import json
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi.testclient import TestClient

from lifeagent.llm import MockClient
from lifeagent.main import create_app

DAY = "2026-01-04"
BOOK = {"title": "虚构书名", "total_pages": 120, "notes": "虚构备注机密"}


@pytest.fixture
def client(engine):
    return TestClient(create_app(engine, MockClient()))


def add(client, **overrides):
    result = client.post("/api/books", json={**BOOK, **overrides})
    assert result.is_success
    return "/api/books/" + result.json()["id"]


def move(client, path, page, minutes=None, day=DAY):
    r = client.put(
        path + "/progress", json=dict(current_page=page, minutes=minutes, day=day)
    )
    assert r.is_success
    return r.json()


def test_lifecycle(client):
    for invalid in [
        {"title": " "},
        {"current_page": 121},
        {"total_pages": 0},
        {"current_page": 1.5},
    ]:
        assert client.post("/api/books", json={**BOOK, **invalid}).status_code == 422
    path = add(client)
    assert (
        client.get(path).json()["started_on"]
        == client.get("/api/config").json()["today"]
    )
    patch = dict(
        title="虚构修订", started_on=DAY, notes="新的虚构备注", total_pages=130
    )
    changed = client.put(path, json=patch).json()
    assert all(changed[k] == v for k, v in patch.items())
    assert move(client, path, 50, 20)["progress_percent"] == 38
    assert client.put(path, json={"total_pages": 49}).status_code == 422
    for invalid in [
        {"current_page": 131},
        {"current_page": -1},
        {"minutes": -1},
        {"source": "entry_confirm"},
    ]:
        assert (
            client.put(
                path + "/progress", json={"day": DAY, "current_page": 12, **invalid}
            ).status_code
            == 422
        )
    assert client.delete(path).json()["deleted_at"]
    assert client.get("/api/books").json() == []
    assert client.get("/api/books/deleted").json()[0]["title"] == patch["title"]
    assert (
        client.put(path + "/progress", json=dict(day=DAY, current_page=51)).status_code
        == 409
    )
    assert (
        len(client.get(path + "/sessions").json())
        == len(client.get(path + "/history").json())
        == 1
    )
    assert client.post(path + "/restore").json()["deleted_at"] is None
    assert not client.get("/api/books/deleted").json()
    assert move(client, path, 55)["current_page"] == 55


def test_completion_and_daily_overwrite(client):
    path = add(client, started_on="2025-12-01")
    done = move(client, path, 120, 35)
    assert done["completed"] and not done["manually_completed"]
    assert done["finished_on"] == client.get("/api/config").json()["today"]
    back = move(client, path, 90)
    assert (
        not back["completed"]
        and not back["manually_completed"]
        and back["finished_on"] is None
    )
    daily = client.get(path + "/sessions").json()
    assert (
        len(daily) == 1
        and daily[0]["minutes"] is None
        and daily[0]["current_page"] == 90
    )
    ops = client.get(path + "/history").json()
    assert len(ops) == 2 and ops[0]["source"] == "manual"
    assert ops[0]["before"] == ops[1]["after"]
    assert ops[0]["before"]["minutes"] == 35 and ops[0]["after"]["minutes"] is None
    manual = client.put(path, json={"completed": True}).json()
    assert manual["manually_completed"] and manual["finished_on"] == done["finished_on"]
    assert client.put(path, json={"finished_on": DAY}).is_success
    assert move(client, path, 10, 0)["finished_on"] == DAY
    reopened = client.put(path, json={"completed": False}).json()
    assert (
        not reopened["completed"]
        and not reopened["manually_completed"]
        and reopened["finished_on"] is None
    )
    move(client, path, 5, 11, "2026-01-02")
    assert client.get("/api/books?day=" + DAY).json()[0]["minutes"] == 0
    assert [s["day"] for s in client.get(path + "/sessions").json()] == [
        DAY,
        "2026-01-02",
    ]


def test_serialized_updates(client):
    path = add(client)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda n: move(client, path, n, n), range(1, 5)))
    ops = client.get(path + "/history").json()
    assert len(ops) == 4
    for newer, older in zip(ops, ops[1:]):
        assert newer["before"] == older["after"]
    latest = client.get(path + "/sessions").json()[0]
    assert (
        latest["current_page"] == latest["minutes"] == ops[0]["after"]["current_page"]
    )


def draft(client):
    entry = client.post(
        "/api/entries", json={"day": DAY, "text": "虚构原文机密"}
    ).json()
    return "/api/entries/" + entry["id"], dict(
        day=DAY, version=entry["version"], items=entry["items"]
    )


def test_confirmation_boundary(client):
    path = add(client)
    key, data = draft(client)
    assert client.get(path + "/history").json() == []
    row = client.put(key, json=data).json()
    assert client.get(path + "/history").json() == []
    data["items"][0].update(
        book_id=path.split("/")[-1], book_page=60, book_minutes=42, minutes=25
    )
    data["items"].extend(
        [
            dict(category="吉他", description="练习", minutes=30),
            dict(category="运动", description="散步", minutes=None),
        ]
    )
    assert client.put(key, json=data).status_code == 409
    assert not client.get(path + "/sessions").json()
    data["version"] = row["version"]
    assert not client.put(key, json=data).json()["book_errors"]
    assert client.get(path).json()["current_page"] == 60
    assert client.get(path + "/sessions").json()[0]["day"] == DAY
    op = client.get(path + "/history").json()[0]
    assert op["source"] == "entry_confirm" and op["after"]["minutes"] == 42
    move(client, path, 61, 80)
    client.put("/api/goals", json=dict(category="阅读", target=100))
    stats = client.get("/api/stats?day=" + DAY + "&weekly=true").json()
    assert stats["goals"]["阅读"]["percent"] == 25
    assert sum(x["minutes"] for x in stats["totals"].values()) == 55
    assert stats["totals"]["运动"]["unknown"] == 1


def test_confirm_even_if_deleted(client):
    path = add(client)
    key, data = draft(client)
    client.delete(path)
    data["items"][0].update(book_id=path.split("/")[-1], book_page=7)
    saved = client.put(key, json=data).json()
    assert saved["confirmed"] and "已删除" in saved["book_errors"][0]
    assert client.get("/api/entries").json()[0]["confirmed"]
    assert not client.get(path + "/history").json()


def test_feedback_context(engine):
    contexts = []

    class Capture(MockClient):
        def chat(self, messages, schema):
            if schema["title"] != "Extraction":
                contexts.append(json.loads(messages[-1]["content"]))
            return super().chat(messages, schema)

    c = TestClient(create_app(engine, Capture()))
    path = add(c)
    move(c, path, 30, 20)
    move(c, path, 40, None, "2026-01-03")
    other = add(c, title="已移除")
    move(c, other, 80, 112)
    c.delete(other)
    key, data = draft(c)
    c.put(key, json=data)
    result = c.post("/api/feedback?day=" + DAY + "&weekly=true").json()
    assert result["reading_advice"] and result["advice"]
    facts = result["reading_books"]
    assert facts["count"] == 1 and facts["minutes"] == 20 and facts["unknown"] == 1
    assert facts["items"][0]["last_day"] == DAY
    assert contexts == [
        dict(reading_books=facts),
        dict(diary_stats=result["diary_stats"], reading_books=facts),
    ]
    for secret in [BOOK["title"], BOOK["notes"], "虚构原文机密", "已移除"]:
        assert secret not in json.dumps(contexts, ensure_ascii=False)


def test_feedback_failure_keeps_facts(engine):
    class Offline(MockClient):
        def chat(self, *args):
            raise httpx.ConnectError("offline")

    c = TestClient(create_app(engine, Offline()))
    move(c, add(c), 18, 12)
    result = c.post("/api/feedback?day=" + DAY).json()
    assert result["error"] == result["reading_error"] == "offline"
    assert (
        result["reading_books"]["minutes"] == 12
        and result["diary_stats"]["totals"] == {}
    )


def test_unsupported_reading_claim_does_not_block_schedule(engine):
    class Hallucination(MockClient):
        def chat(self, messages, schema):
            if schema["title"] == "ReadingAdvice":
                claim = {"observation": "已有读完的书", "action": "制定下次阅读计划"}
                return json.dumps({"message": {"content": json.dumps(claim)}})
            return super().chat(messages, schema)

    c = TestClient(create_app(engine, Hallucination()))
    add(c)
    report = c.post("/api/feedback?day=" + DAY).json()
    assert report["reading_books"]["completed"] == 0
    assert report["reading_error"] == "validation"
    assert report["reading_advice"] is None
    assert report["advice"]["focus"] == "阅读"

def test_unknown_length_and_later_edit(client):
    created = client.post("/api/books", json={"title": "虚构电子书"}).json()
    path = "/api/books/" + created["id"]
    assert created["total_pages"] is created["progress_percent"] is None
    assert not created["completed"]
    assert move(client, path, 40, 20)["progress_percent"] is None
    facts = client.post("/api/feedback?day=" + DAY).json()["reading_books"]
    assert facts["items"][0]["progress_percent"] is None
    assert client.put(path, json={"total_pages": 39}).status_code == 422
    assert client.put(path, json={"total_pages": 80}).json()["progress_percent"] == 50
    assert client.put(path, json={"total_pages": None}).json()["progress_percent"] is None
    assert client.put(path, json={"completed": True}).json()["completed"]
    assert client.put(path, json={"completed": False}).json()["completed"] is False
    assert client.put(path, json={"total_pages": 40}).json()["completed"]


def test_minutes_only_and_lifetime_summary(client):
    path = add(client, total_pages=None)
    move(client, path, 34, 12, "2026-01-01")
    response = client.put(path + "/progress", json={"day": DAY, "minutes": 21})
    assert response.json()["current_page"] == 34
    key, data = draft(client)
    data["items"][0].update(book_id=path.split("/")[-1], book_minutes=23)
    assert client.put(key, json=data).json()["book_errors"] == []
    book = client.get("/api/books?day=2025-12-01").json()[0]
    assert book["current_page"] == 34 and book["last_read"] == DAY
    assert book["reading_days"] == 2 and book["total_minutes"] == 35
    assert book["session_day"] is None
