import json

import httpx
import pytest
from fastapi.testclient import TestClient

from lifeagent.llm import MockClient
from lifeagent.main import create_app

DAY = "2026-01-04"
BASE = "/api/workouts"
QUERY = "?day=" + DAY
WEEK = QUERY + "&weekly=true"
SESSION = dict(day=DAY, kind="有氧", minutes=30, notes="虚构私密训练")
SPORT = dict(category="运动", minutes=70, description="虚构活动详情")


@pytest.fixture
def client(engine):
    return TestClient(create_app(engine, MockClient()))


def create(c, **fields):
    response = c.post(BASE, json=SESSION | fields)
    assert response.status_code == 201
    return response.json()


def draft(c, items):
    data = c.post("/api/entries", json=dict(day=DAY, text="虚构日记原文")).json()
    return data["id"], dict(day=DAY, items=items, version=data["version"])


def test_crud_and_week(client):
    c = client
    a = create(c)
    assert a["entry_id"] is None
    key = BASE + "/" + a["id"]
    assert c.get(key).json() == a
    b = create(c, kind="其他", minutes=10)
    assert c.get(BASE + QUERY).json() == [b, a]
    assert c.get(BASE + "/summary" + QUERY).json()["total_minutes"] == 40
    create(c, day="2026-01-05")
    update = dict(day="2025-12-29", kind="力量", minutes=40, notes="修订")
    edited = c.put(key, json=update).json()
    assert edited.items() >= update.items()
    assert c.get(BASE + WEEK).json() == [b, edited]
    summary = c.get(BASE + "/summary" + WEEK).json()
    assert summary == dict(
        start="2025-12-29",
        end=DAY,
        last_day=DAY,
        active_days=2,
        rest_days=5,
        session_count=2,
        total_minutes=50,
        by_kind={
            "有氧": dict(count=0, minutes=0),
            "其他": dict(count=1, minutes=10),
            "力量": dict(count=1, minutes=40),
        },
    )
    assert c.delete(key).json()["deleted_at"]
    assert c.get(BASE + "/deleted").json()[0]["id"] == a["id"]
    assert c.get(BASE + WEEK).json() == [b]
    assert c.put(key, json=SESSION).status_code == 409
    assert c.get(BASE + "/summary" + WEEK).json()["total_minutes"] == 10
    assert c.post(key + "/restore").json()["deleted_at"] is None
    assert c.get(BASE + "/summary" + WEEK).json() == summary
    assert c.put(key, json=SESSION).is_success
    assert c.get(BASE + "/summary" + QUERY).json()["active_days"] == 1


def test_validation(client):
    for bad in [None, 0, -1, 1441, False, "12", 1.5]:
        assert client.post(BASE, json=SESSION | dict(minutes=bad)).status_code == 422
    for bad in [
        dict(day=DAY, kind="其他"),
        SESSION | dict(kind="散步"),
        SESSION | dict(notes="长" * 1001),
    ]:
        assert client.post(BASE, json=bad).status_code == 422
    assert create(client, minutes=1440, notes=None)["minutes"] == 1440


def test_confirm_and_skip(client):
    c = client
    key, revision = draft(c, [SPORT, SPORT | dict(minutes=None)])
    path = "/api/entries/" + key
    assert c.post(BASE, json=SESSION | dict(entry_id=key)).status_code == 409
    saved = c.put(path, json=revision).json()
    assert saved["confirmed"]
    assert c.put(path, json=revision).status_code == 409
    assert c.get(BASE + WEEK).json() == []
    assert c.get("/api/stats" + QUERY).json()["totals"] == {}
    assert c.post(BASE, json=SESSION | dict(entry_id=key, minutes=0)).status_code == 422
    assert c.get("/api/entries").json()[0]["confirmed"]
    first = create(c, entry_id=key)
    second = create(c, entry_id=key, minutes=12)
    assert first["entry_id"] == second["entry_id"] == key
    assert c.delete(path + "?version=" + str(saved["version"])).is_success
    assert all(w["entry_id"] is None for w in c.get(BASE + QUERY).json())
    assert c.get("/api/stats" + QUERY).json()["totals"]["运动"]["minutes"] == 42
    key, revision = draft(c, [SPORT | dict(category="生活")])
    assert c.put("/api/entries/" + key, json=revision).is_success
    assert c.post(BASE, json=SESSION | dict(entry_id=key)).status_code == 409


def test_sources_and_goal(client):
    c = client
    c.put("/api/goals", json=dict(category="运动", target=30))
    key, revision = draft(
        c,
        [
            SPORT,
            SPORT | dict(minutes=None),
            SPORT | dict(category="阅读", minutes=25),
            SPORT | dict(category="吉他", minutes=30),
        ],
    )
    c.put("/api/entries/" + key, json=revision)

    def stats():
        return c.get("/api/stats" + WEEK).json()

    before = stats()
    assert before["goals"]["运动"]["percent"] == 0
    assert "运动" not in before["totals"]
    assert before["totals"]["阅读"] == dict(
        count=1, minutes=25, unknown=0, source="entries"
    )
    assert before["totals"]["吉他"]["minutes"] == 30
    row = create(c, minutes=38)
    path = BASE + "/" + row["id"]
    assert stats()["goals"]["运动"]["percent"] == 126
    assert stats()["totals"]["运动"] == dict(
        count=1, minutes=38, unknown=0, source="workouts"
    )
    c.delete(path)
    assert stats() == before
    c.post(path + "/restore")
    assert stats()["goals"]["运动"]["minutes"] == 38


def test_feedback_privacy(engine):
    calls = []

    class Capture(MockClient):
        def chat(self, messages, schema):
            if schema["title"] != "Extraction":
                calls.append(json.loads(messages[-1]["content"]))
            return super().chat(messages, schema)

    c = TestClient(create_app(engine, Capture()))
    key, revision = draft(c, [SPORT, SPORT | dict(category="睡眠", minutes=400)])
    c.put("/api/entries/" + key, json=revision)
    create(c, entry_id=key)
    c.delete(BASE + "/" + create(c, minutes=80)["id"])
    result = c.post("/api/feedback" + WEEK).json()
    assert result["workout_review"] and result["advice"]
    assert result["workout_stats"]["total_minutes"] == 30
    assert list(result["diary_stats"]["totals"]) == ["睡眠"]
    assert calls == [
        dict(workout_stats=result["workout_stats"]),
        dict(
            workout_stats=result["workout_stats"],
            diary_stats=result["diary_stats"],
            goals={},
        ),
    ]
    for value in [key, SESSION["notes"], SPORT["description"], "虚构日记原文"]:
        assert value not in json.dumps(calls, ensure_ascii=False)


def test_feedback_errors(engine):
    class Faulty(MockClient):
        def chat(self, messages, schema):
            if schema["title"] == "WorkoutReview":
                claim = dict(observation="以力量为主", action="保持短记录习惯")
                return json.dumps({"message": {"content": json.dumps(claim)}})
            raise httpx.ConnectError("offline")

    c = TestClient(create_app(engine, Faulty()))
    create(c)
    result = c.post("/api/feedback" + QUERY).json()
    assert result["workout_error"] == "validation"
    assert result["error"] == "offline"
    assert result["workout_stats"]["total_minutes"] == 30
    assert len(c.get(BASE + QUERY).json()) == 1
