from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, insert, select, update
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import ai
from .config import get_settings
from .db import create_database_engine, entries, goals, reports
from .llm import MockClient, Ollama
from .schemas import Category, Goal, Input, Revision
from .stats import summarize
from .workouts import workout_router


def create_app(engine=None, client=None):
    app = FastAPI(title="LifeAgent", version="0.1.0")
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
    settings = get_settings()
    db = engine or create_database_engine(settings)
    model = client or (MockClient() if settings.mock else Ollama(settings))
    app.include_router(workout_router(db, settings.timezone))
    visible = [c for c in entries.c if c.name != "trace"]

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/config")
    def config():
        return dict(
            today=datetime.now(ZoneInfo(settings.timezone)).date(),
            model=model.model,
            categories=Category.__args__,
        )

    @app.post("/api/entries")
    def record(data: Input):
        key = str(uuid4())
        with db.begin() as conn:
            conn.execute(
                insert(entries).values(
                    id=key,
                    created=datetime.now(timezone.utc).isoformat(),
                    text=data.text,
                    day=data.day,
                    items=[],
                    confirmed=False,
                    version=0,
                    trace={"error": "pending"},
                )
            )
        result, trace = ai.extract(model, data)
        with db.begin() as conn:
            row = (
                conn.execute(
                    update(entries)
                    .where(entries.c.id == key, entries.c.version == 0)
                    .values(
                        items=result["items"] if result else [], trace=trace, version=1
                    )
                    .returning(*visible)
                )
                .mappings()
                .first()
            )
            if not row:
                raise HTTPException(409, "记录已更新，请刷新")
            return dict(row, error=trace["error"])

    @app.get("/api/entries")
    def history(start: date | None = None, end: date | None = None, offset: int = 0):
        query = select(*visible)
        if start:
            query = query.where(entries.c.day >= start)
        if end:
            query = query.where(entries.c.day <= end)
        with db.connect() as conn:
            return (
                conn.execute(
                    query.order_by(entries.c.day.desc(), entries.c.created.desc())
                    .limit(50)
                    .offset(max(offset, 0))
                )
                .mappings()
                .all()
            )

    @app.put("/api/entries/{key}")
    def confirm(key: str, revision: Revision):
        with db.begin() as conn:
            row = (
                conn.execute(
                    update(entries)
                    .where(entries.c.id == key, entries.c.version == revision.version)
                    .values(
                        **revision.model_dump(exclude={"version"}),
                        confirmed=True,
                        version=revision.version + 1,
                    )
                    .returning(*visible)
                )
                .mappings()
                .first()
            )
            if not row:
                raise HTTPException(409, "记录已变更，请刷新后重试")
            return row

    @app.delete("/api/entries/{key}")
    def remove(key: str, version: int):
        with db.begin() as conn:
            if not conn.execute(
                delete(entries).where(entries.c.id == key, entries.c.version == version)
            ).rowcount:
                raise HTTPException(409, "记录已变更，请刷新")
        return {"deleted": True}

    @app.put("/api/goals")
    def set_goal(goal: Goal):
        with db.begin() as conn:
            conn.execute(delete(goals).where(goals.c.category == goal.category))
            conn.execute(insert(goals).values(**goal.model_dump()))
        return goal

    @app.delete("/api/goals/{category}")
    def drop_goal(category: Category):
        with db.begin() as conn:
            conn.execute(delete(goals).where(goals.c.category == category))
        return {"deleted": True}

    @app.get("/api/stats")
    def stats(day: date, weekly: bool = False):
        with db.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
            return summarize(conn, day, weekly)

    @app.post("/api/feedback")
    def feedback(day: date, weekly: bool = False):
        facts = stats(day, weekly)
        if not facts["totals"]:
            raise HTTPException(400, "请先确认非运动活动或保存训练")
        training = facts["workout_stats"]
        review = review_trace = None
        if training["session_count"]:
            review, review_trace = ai.review_training(model, training)
        advice, trace = ai.feedback(model, facts)
        trace["workout"] = review_trace
        key = str(uuid4())
        with db.begin() as conn:
            conn.execute(insert(reports).values(id=key, facts=facts, trace=trace))
        return dict(
            id=key,
            facts=facts,
            advice=advice,
            error=trace["error"],
            workout_review=review,
            workout_error=review_trace and review_trace["error"],
            **ai.feedback_sources(facts),
        )

    dist = Path(__file__).resolve().parents[2] / "web" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app()
