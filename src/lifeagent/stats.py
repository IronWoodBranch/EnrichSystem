from datetime import timedelta

from sqlalchemy import select

from .db import entries, goals, workouts
from .schemas import WorkoutKind


def period(day, weekly):
    start = day - timedelta(days=day.weekday()) if weekly else day
    end = start + timedelta(days=6 if weekly else 0)
    return start, end


def workout_summary(conn, start, end):
    by_kind = {k: {"count": 0, "minutes": 0} for k in WorkoutKind.__args__}
    days = set()
    query = select(workouts.c.day, workouts.c.kind, workouts.c.minutes).where(
        workouts.c.day.between(start, end), workouts.c.deleted_at.is_(None)
    )
    for day, kind, minutes in conn.execute(query):
        days.add(day)
        by_kind[kind]["count"] += 1
        by_kind[kind]["minutes"] += minutes
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "session_count": sum(v["count"] for v in by_kind.values()),
        "total_minutes": sum(v["minutes"] for v in by_kind.values()),
        "by_kind": by_kind,
        "active_days": len(days),
        "rest_days": (end - start).days + 1 - len(days),
        "last_day": max(days).isoformat() if days else None,
    }


def summarize(conn, day, weekly):
    start, end = period(day, weekly)
    rows = conn.execute(
        select(entries.c["items"]).where(
            entries.c.confirmed, entries.c.day.between(start, end)
        )
    )
    totals = {}
    for items in rows.scalars():
        for item in items:
            if item["category"] == "运动":
                continue
            bucket = totals.setdefault(
                item["category"], dict(count=0, minutes=0, unknown=0, source="entries")
            )
            bucket["count"] += 1
            bucket["unknown"] += int(item["minutes"] is None)
            bucket["minutes"] += item["minutes"] or 0
    training = workout_summary(conn, start, end)
    if training["session_count"]:
        totals["运动"] = {
            "count": training["session_count"],
            "minutes": training["total_minutes"],
            "unknown": 0,
            "source": "workouts",
        }
    targets = {}
    if weekly:
        for category, target in conn.execute(select(goals)):
            minutes = totals.get(category, {}).get("minutes", 0)
            targets[category] = dict(
                target=target, minutes=minutes, percent=minutes * 100 // target
            )
    return dict(
        start=start.isoformat(),
        end=end.isoformat(),
        totals=totals,
        goals=targets,
        workout_stats=training,
    )
