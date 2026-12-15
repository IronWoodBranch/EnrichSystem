"""Run both AI tasks with fictional data, without API or database access."""

from datetime import date

from .ai import extract, feedback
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
        "totals": {"阅读": {"minutes": 20, "unknown": 0, "count": 1}},
        "goals": {},
    }
    failed = False
    for task, data in [(extract, sample), (feedback, facts)]:
        result, trace = task(client, data)
        print(task.__name__, client.model, trace["elapsed_ms"], "ms", result or trace["error"])
        failed |= result is None
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
