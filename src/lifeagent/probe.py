"""Run AI tasks with fictional data, without API or database access."""

from datetime import date

from .ai import extract, feedback, review_training
from .config import get_settings
from .llm import MockClient, Ollama
from .schemas import Input


def main():
    settings = get_settings()
    client = MockClient() if settings.mock else Ollama(settings)
    sample = Input(text="今天读了二十分钟虚构小说。", day=date(2026, 1, 1))
    facts = {
        "start": sample.day.isoformat(),
        "end": sample.day.isoformat(),
        "totals": {
            "运动": {"minutes": 30, "unknown": 0, "count": 1, "source": "workouts"},
            "阅读": {"minutes": 20, "unknown": 0, "count": 1},
        },
        "goals": {},
        "workout_stats": {
            "start": sample.day.isoformat(),
            "end": sample.day.isoformat(),
            "session_count": 1,
            "total_minutes": 30,
            "by_kind": {
                "有氧": {"count": 1, "minutes": 30},
                "力量": {"count": 0, "minutes": 0},
                "其他": {"count": 0, "minutes": 0},
            },
            "active_days": 1,
            "rest_days": 0,
            "last_day": sample.day.isoformat(),
        },
    }
    failed = False
    for task, data in [
        (extract, sample),
        (review_training, facts["workout_stats"]),
        (feedback, facts),
    ]:
        result, trace = task(client, data)
        print(
            task.__name__,
            client.model,
            trace["elapsed_ms"],
            "ms",
            result or trace["error"],
        )
        failed |= result is None
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
