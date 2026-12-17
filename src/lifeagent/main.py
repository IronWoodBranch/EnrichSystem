from datetime import UTC, date, datetime, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import ai
from .books import book_router, update_progress
from .config import get_settings
from .db import create_database_engine, entries, goals, reports
from .llm import MockClient, Ollama
from .schemas import Category, Goal, Input, Progress, Revision
from .stats import reading_facts, summarize


def create_app(engine=None, client=None):
    app = FastAPI(title="LifeAgent", version="0.1.0")
    settings = get_settings()
    hosts = ["localhost", "127.0.0.1", "testserver"]
    if settings.tailscale_ip:
        hosts.append(str(settings.tailscale_ip))
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    db = engine or create_database_engine(settings)
    model = client or (MockClient() if settings.mock else Ollama(settings))
    app.include_router(book_router(db))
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
                    created=datetime.now(UTC).isoformat(),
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
                        day=revision.day,
                        items=[
                            item.model_dump(
                                include={"category", "description", "minutes"}
                            )
                            for item in revision.items
                        ],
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
        # The entry commit is durable before any book side effects.
        errors = []
        for index, item in enumerate(revision.items):
            if not item.book_id:
                continue
            progress = Progress(
                day=revision.day,
                current_page=item.book_page,
                minutes=item.book_minutes
                if "book_minutes" in item.model_fields_set
                else item.minutes,
            )
            try:
                with db.begin() as conn:
                    update_progress(
                        conn, item.book_id, progress, source="entry_confirm"
                    )
            except (HTTPException, SQLAlchemyError) as exc:
                detail = (
                    exc.detail if isinstance(exc, HTTPException) else "数据库写入失败"
                )
                errors.append(f"第 {index + 1} 项书单未更新：{detail}")
        return dict(row, book_errors=errors)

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
        with db.connect() as conn:
            return summarize(conn, day, weekly)

    @app.post("/api/feedback")
    def feedback(day: date, weekly: bool = False):
        with db.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
            facts = summarize(conn, day, weekly)
            reading = reading_facts(conn, facts)
        review = review_trace = None
        if reading["count"]:
            review, review_trace = ai.reading_review(model, reading)
            advice, trace = ai.schedule(model, facts, reading)
        elif facts["totals"]:
            advice, trace = ai.feedback(model, facts)
        else:
            raise HTTPException(400, "请先确认记录或添加书籍")
        sources = dict(diary_stats=facts, reading_books=reading)
        key = str(uuid4())
        with db.begin() as conn:
            conn.execute(
                insert(reports).values(
                    id=key, facts=sources, trace=dict(trace, reading=review_trace)
                )
            )
        return dict(
            id=key,
            facts=facts,
            **sources,
            advice=advice,
            error=trace["error"],
            reading_advice=review,
            reading_error=review_trace and review_trace["error"],
        )

    dist = Path(__file__).resolve().parents[2] / "web" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app()
