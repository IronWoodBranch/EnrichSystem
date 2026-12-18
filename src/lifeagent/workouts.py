from datetime import UTC, date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException
from sqlalchemy import insert, select, update

from .db import entries, workouts
from .schemas import NewWorkout, Workout
from .stats import period, workout_summary


def workout_router(db, timezone):
    router = APIRouter(prefix="/api/workouts", tags=["训练"])

    def selected(day, weekly):
        return period(day or datetime.now(ZoneInfo(timezone)).date(), weekly)

    @router.get("")
    def listing(day: date | None = None, weekly: bool = False):
        start, end = selected(day, weekly)
        return rows(
            workouts.c.deleted_at.is_(None) & workouts.c.day.between(start, end)
        )

    @router.get("/deleted")
    def deleted():
        return rows(workouts.c.deleted_at.is_not(None))

    def rows(condition):
        query = (
            select(workouts)
            .where(condition)
            .order_by(workouts.c.day.desc(), workouts.c.created_at.desc())
        )
        with db.connect() as conn:
            return conn.execute(query).mappings().all()

    @router.get("/summary")
    def summary(day: date | None = None, weekly: bool = False):
        with db.connect() as conn:
            return workout_summary(conn, *selected(day, weekly))

    @router.post("", status_code=201)
    def create(data: NewWorkout):
        with db.begin() as conn:
            if data.entry_id:
                entry = conn.execute(
                    select(entries.c.confirmed, entries.c["items"])
                    .where(entries.c.id == data.entry_id)
                    .with_for_update()
                ).first()
                if (
                    not entry
                    or not entry.confirmed
                    or not any(item["category"] == "运动" for item in entry[1])
                ):
                    raise HTTPException(409, "来源日记不存在或未确认运动活动")
            now = datetime.now(UTC)
            return (
                conn.execute(
                    insert(workouts)
                    .values(
                        id=str(uuid4()),
                        created_at=now,
                        updated_at=now,
                        **data.model_dump(),
                    )
                    .returning(workouts)
                )
                .mappings()
                .one()
            )

    @router.get("/{key}")
    def get(key: str):
        found = rows(workouts.c.id == key)
        if not found:
            raise HTTPException(404, "训练不存在")
        return found[0]

    def change(key, values, restoring=False):
        with db.begin() as conn:
            row = conn.execute(
                select(workouts.c.deleted_at)
                .where(workouts.c.id == key)
                .with_for_update()
            ).first()
            if not row:
                raise HTTPException(404, "训练不存在")
            if bool(row.deleted_at) != restoring:
                raise HTTPException(
                    409, "训练已删除，请先恢复" if row.deleted_at else "训练未删除"
                )
            return (
                conn.execute(
                    update(workouts)
                    .where(workouts.c.id == key)
                    .values(**values, updated_at=datetime.now(UTC))
                    .returning(workouts)
                )
                .mappings()
                .one()
            )

    @router.put("/{key}")
    def edit(key: str, data: Workout):
        return change(key, data.model_dump())

    @router.delete("/{key}")
    def remove(key: str):
        return change(key, {"deleted_at": datetime.now(UTC)})

    @router.post("/{key}/restore")
    def restore(key: str):
        return change(key, {"deleted_at": None}, restoring=True)

    return router
