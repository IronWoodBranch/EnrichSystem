from datetime import timedelta

from sqlalchemy import select

from .db import entries, goals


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
