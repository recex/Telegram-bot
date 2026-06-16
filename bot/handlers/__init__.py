"""Handler registration for the Guardian bot."""

from __future__ import annotations

from telegram.ext import Application

from . import admin, antiflood, basic, captcha, filters_words, notes, rules, warns, welcome


def register_all(app: Application) -> None:
    """Register every handler group on the application.

    Order matters: command handlers are registered first, then the
    lower-priority message handlers (anti-flood, blacklist, filters)."""
    basic.register(app)
    admin.register(app)
    warns.register(app)
    rules.register(app)
    notes.register(app)
    welcome.register(app)
    captcha.register(app)
    filters_words.register(app)
    antiflood.register(app)
