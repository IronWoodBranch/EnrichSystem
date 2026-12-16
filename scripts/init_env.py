"""Generate local PostgreSQL credentials only on first setup."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
template = (root / ".env.example").read_text(encoding="utf-8")
try:
    with (root / ".env").open("x", encoding="utf-8") as output:
        output.write(template.replace(
            "LIFEAGENT_POSTGRES_PASSWORD=\n",
            f"LIFEAGENT_POSTGRES_PASSWORD={secrets.token_hex(32)}\n",
        ))
except FileExistsError:
    print("Existing .env preserved. Check PostgreSQL settings before starting.")
