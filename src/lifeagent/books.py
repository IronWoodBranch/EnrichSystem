"""Book mutations share a row lock. A session is a snapshot, not a delta."""

from datetime import UTC, date, datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException
from sqlalchemy import and_, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as upsert

from .config import get_settings
from .db import books, history, sessions
from .schemas import BookCreate, BookEdit, Progress


def today():
    return datetime.now(ZoneInfo(get_settings().timezone)).date()


def present(row):
    total = row["total_pages"]
    return dict(row, progress_percent=row["current_page"] * 100 // total if total else None)


def find(conn, key, *, writing=False):
    query = select(books).where(books.c.id == key)
    row = conn.execute(query.with_for_update() if writing else query).mappings().first()
    if not row:
        raise HTTPException(404, "没有这本书")
    if writing and row.deleted_at:
        raise HTTPException(409, "书籍已删除，请先恢复")
    return row


def completion(page, total, old=None, manual=None, finish=None):
    if total is not None and page > total:
        raise HTTPException(422, "当前页不能超过总页数")
    marked = manual if manual is not None else bool(old and old.manually_completed)
    done = marked or (manual is None and page == total)
    if finish and not done:
        raise HTTPException(422, "未完成的书不能填写结束日期")
    previous = old.finished_on if old and manual is None else None
    return dict(
        completed=done,
        manually_completed=marked,
        finished_on=(finish or previous or today()) if done else None,
    )


def snapshot(book, minutes):
    return dict(
        current_page=book.current_page,
        minutes=minutes,
        completed=book.completed,
        manually_completed=book.manually_completed,
        finished_on=book.finished_on.isoformat() if book.finished_on else None,
    )


def save_change(conn, old, changes, day, source, progress=None):
    prior = conn.scalar(
        select(sessions.c.minutes).where(
            sessions.c.book_id == old.id, sessions.c.day == day
        )
    )
    row = (
        conn.execute(
            update(books).where(books.c.id == old.id).values(**changes).returning(books)
        )
        .mappings()
        .one()
    )
    before = snapshot(old, prior)
    after = snapshot(row, progress.minutes if progress else prior)
    now = datetime.now(UTC)
    if progress:
        values = dict(
            current_page=progress.current_page, minutes=progress.minutes, updated_at=now
        )
        conn.execute(
            upsert(sessions)
            .values(book_id=old.id, day=day, **values)
            .on_conflict_do_update(index_elements=["book_id", "day"], set_=values)
        )
    if progress or before != after:
        conn.execute(
            insert(history).values(
                book_id=old.id,
                day=day,
                before=before,
                after=after,
                source=source,
                created_at=now,
            )
        )
    return present(row)


def update_progress(conn, key, data, *, source="manual"):
    old = find(conn, key, writing=True)
    if data.current_page is None:
        data = data.model_copy(update={"current_page": old.current_page})
        changes = {"current_page": old.current_page}
    else:
        changes = completion(data.current_page, old.total_pages, old)
        changes["current_page"] = data.current_page
    return save_change(conn, old, changes, data.day, source, data)


def book_router(db):
    router = APIRouter(prefix="/api/books", tags=["阅读书单"])

    def listing(day, deleted):
        summary = (
            select(
                sessions.c.book_id,
                func.max(sessions.c.day).label("last_read"),
                func.sum(sessions.c.minutes).label("total_minutes"),
                func.count().label("reading_days"),
            )
            .group_by(sessions.c.book_id)
            .subquery()
        )
        query = (
            select(
                books, sessions.c.minutes, sessions.c.day.label("session_day"),
                summary.c.last_read, summary.c.total_minutes, summary.c.reading_days,
            )
            .outerjoin(summary, summary.c.book_id == books.c.id)
            .outerjoin(
                sessions,
                and_(
                    sessions.c.book_id == books.c.id, sessions.c.day == (day or today())
                ),
            )
            .where(
                books.c.deleted_at.is_not(None)
                if deleted
                else books.c.deleted_at.is_(None)
            )
            .order_by(
                books.c.completed, books.c.started_on.desc(), books.c.title, books.c.id
            )
        )
        with db.connect() as conn:
            return [present(row) for row in conn.execute(query).mappings()]

    @router.get("")
    def active(day: date | None = None):
        return listing(day, False)

    @router.get("/deleted")
    def deleted(day: date | None = None):
        return listing(day, True)

    @router.post("")
    def create(data: BookCreate):
        state = completion(
            data.current_page,
            data.total_pages,
            manual=data.completed,
            finish=data.finished_on,
        )
        with db.begin() as conn:
            row = (
                conn.execute(
                    insert(books)
                    .values(
                        id=str(uuid4()),
                        title=data.title,
                        total_pages=data.total_pages,
                        current_page=data.current_page,
                        notes=data.notes,
                        started_on=data.started_on or today(),
                        **state,
                    )
                    .returning(books)
                )
                .mappings()
                .one()
            )
            return present(row)

    @router.get("/{key}")
    def get(key: str):
        with db.connect() as conn:
            return present(find(conn, key))

    @router.put("/{key}")
    def edit(key: str, data: BookEdit):
        with db.begin() as conn:
            old = find(conn, key, writing=True)
            changes = data.model_dump(exclude_unset=True)
            total = changes.get("total_pages", old.total_pages)
            if data.completed is not None or total != old.total_pages:
                changes.update(
                    completion(
                        old.current_page,
                        total,
                        old,
                        data.completed,
                        data.finished_on,
                    )
                )
            elif "finished_on" in changes and bool(data.finished_on) != old.completed:
                raise HTTPException(422, "请核对完成状态和结束日期")
            if not changes:
                return present(old)
            return save_change(conn, old, changes, today(), "manual")

    @router.put("/{key}/progress")
    def progress(key: str, data: Progress):
        with db.begin() as conn:
            return update_progress(conn, key, data)

    def set_deleted(key, value):
        with db.begin() as conn:
            row = (
                conn.execute(
                    update(books)
                    .where(books.c.id == key)
                    .values(deleted_at=value)
                    .returning(books)
                )
                .mappings()
                .first()
            )
            if not row:
                raise HTTPException(404, "没有这本书")
            return present(row)

    @router.delete("/{key}")
    def remove(key: str):
        return set_deleted(key, datetime.now(UTC))

    @router.post("/{key}/restore")
    def restore(key: str):
        return set_deleted(key, None)

    @router.get("/{key}/sessions")
    def daily(key: str):
        with db.connect() as conn:
            find(conn, key)
            return (
                conn.execute(
                    select(sessions)
                    .where(sessions.c.book_id == key)
                    .order_by(sessions.c.day.desc())
                )
                .mappings()
                .all()
            )

    @router.get("/{key}/history")
    def operations(key: str):
        with db.connect() as conn:
            find(conn, key)
            return (
                conn.execute(
                    select(history)
                    .where(history.c.book_id == key)
                    .order_by(history.c.id.desc())
                )
                .mappings()
                .all()
            )

    return router
