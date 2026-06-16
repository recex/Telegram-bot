"""Entrypoint: ``python -m bot``."""

from __future__ import annotations

import logging

from telegram.ext import Application

from .config import Config
from .database import Database
from .handlers import register_all


def main() -> None:
    config = Config.from_env()

    logging.basicConfig(
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        level=getattr(logging, config.log_level, logging.INFO),
    )
    logger = logging.getLogger(__name__)

    db = Database(config.database_url)

    app: Application = (  # type: ignore[type-arg]
        Application.builder().token(config.bot_token).build()
    )
    app.bot_data["config"] = config
    app.bot_data["db"] = db

    register_all(app)

    logger.info("Guardian bot starting (polling)…")
    app.run_polling(allowed_updates=["message", "chat_member", "callback_query"])


if __name__ == "__main__":
    main()
