from datetime import date, timedelta

from sqlalchemy import func, select, true

from .db import books, entries, goals, sessions


def summarize(conn, day, weekly):
    start = day - timedelta(days=day.weekday()) if weekly else day
    end = start + timedelta(days=6 if weekly else 0)
    rows = conn.execute(
        select(entries.c["items"]).where(
            entries.c.confirmed, entries.c.day.between(start, end)
        )
    )
    totals = {}
    for items in rows.scalars():
        for item in items:
            bucket = totals.setdefault(
                item["category"], dict(count=0, minutes=0, unknown=0)
            )
            bucket["count"] += 1
            bucket["unknown"] += int(item["minutes"] is None)
            bucket["minutes"] += item["minutes"] or 0
    targets = {}
    if weekly:
        for category, target in conn.execute(select(goals)):
            minutes = totals.get(category, {}).get("minutes", 0)
            targets[category] = dict(
                target=target, minutes=minutes, percent=minutes * 100 // target
            )
    return dict(
        start=start.isoformat(), end=end.isoformat(), totals=totals, goals=targets
    )


def reading_facts(conn, diary):
    """Only allow-listed facts leave the book store. Refer to books by position."""

    start, end = (date.fromisoformat(diary[key]) for key in ("start", "end"))
    latest = (
        select(sessions.c.day, sessions.c.minutes)
        .where(sessions.c.book_id == books.c.id, sessions.c.day <= end)
        .order_by(sessions.c.day.desc())
        .limit(1)
        .lateral()
    )
    query = (
        select(
            books.c.id,
            books.c.current_page,
            books.c.total_pages,
            books.c.completed,
            books.c.started_on,
            books.c.finished_on,
            latest.c.day,
            latest.c.minutes,
        )
        .outerjoin(latest, true())
        .where(books.c.deleted_at.is_(None))
        .order_by(books.c.id)
    )
    items = []
    for row in conn.execute(query):
        items.append(
            dict(
                current_page=row.current_page,
                total_pages=row.total_pages,
                progress_percent=(row.current_page * 100 // row.total_pages if row.total_pages else None),
                completed=row.completed,
                started_on=row.started_on.isoformat(),
                finished_on=row.finished_on.isoformat() if row.finished_on else None,
                last_day=row.day.isoformat() if row.day else None,
                last_minutes=row.minutes,
            )
        )
    counts = conn.execute(
        select(
            func.count().label("n"),
            func.count(sessions.c.minutes).label("known"),
            func.sum(sessions.c.minutes).label("minutes"),
        )
        .select_from(sessions)
        .join(books)
        .where(books.c.deleted_at.is_(None), sessions.c.day.between(start, end))
    ).one()
    completed = sum(item["completed"] for item in items)
    return dict(
        start=diary["start"],
        end=diary["end"],
        count=len(items),
        completed=completed,
        reading=len(items) - completed,
        items=items,
        minutes=counts.minutes or 0,
        unknown=counts.n - counts.known,
        sessions=counts.n,
    )
