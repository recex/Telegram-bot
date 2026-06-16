"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _parse_int_set(raw: str | None) -> frozenset[int]:
    if not raw:
        return frozenset()
    ids: set[int] = set()
    for chunk in raw.replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            ids.add(int(chunk))
        except ValueError as exc:  # pragma: no cover - defensive
            raise ValueError(f"Invalid user id in SUDO_USERS: {chunk!r}") from exc
    return frozenset(ids)


@dataclass(frozen=True)
class Config:
    """Runtime configuration for the bot."""

    bot_token: str
    database_url: str = "sqlite:///guardian.db"
    log_level: str = "INFO"
    sudo_users: frozenset[int] = field(default_factory=frozenset)

    @classmethod
    def from_env(cls) -> Config:
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "BOT_TOKEN is not set. Create a bot with @BotFather and set BOT_TOKEN "
                "in your environment or .env file."
            )
        return cls(
            bot_token=token,
            database_url=os.getenv("DATABASE_URL", "sqlite:///guardian.db").strip()
            or "sqlite:///guardian.db",
            log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
            sudo_users=_parse_int_set(os.getenv("SUDO_USERS")),
        )
