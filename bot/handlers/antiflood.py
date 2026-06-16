"""Anti-flood: auto-mute users who send too many messages in a short window."""

from __future__ import annotations

import time

from telegram import ChatPermissions, Update
from telegram.constants import ChatType, ParseMode
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from ..utils import admin_required, get_db, group_only, is_admin

_FLOOD_GROUP = 10


def _flood_key(chat_id: int, user_id: int) -> str:
    return f"flood:{chat_id}:{user_id}"


async def _check_flood(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    user = update.effective_user
    message = update.effective_message
    if chat is None or user is None or message is None:
        return
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return

    db = get_db(context)
    settings = db.get_settings(chat.id)
    if not settings.antiflood_enabled:
        return

    if await is_admin(chat, user.id, context):
        return

    key = _flood_key(chat.id, user.id)
    now = time.monotonic()
    timestamps: list[float] = context.chat_data.setdefault(key, [])  # type: ignore[union-attr]

    window = settings.antiflood_window
    timestamps[:] = [t for t in timestamps if now - t < window]
    timestamps.append(now)

    if len(timestamps) >= settings.antiflood_limit:
        timestamps.clear()
        try:
            await chat.restrict_member(user.id, permissions=ChatPermissions())
        except TelegramError:
            return
        try:
            await message.reply_text(
                f"Flood detected — {user.full_name} has been muted.",
                parse_mode=ParseMode.HTML,
            )
        except TelegramError:
            pass


@group_only
@admin_required
async def antiflood(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    db = get_db(context)

    if not args:
        settings = db.get_settings(chat.id)
        status = "ON" if settings.antiflood_enabled else "OFF"
        await message.reply_text(
            f"Anti-flood is <b>{status}</b> (limit {settings.antiflood_limit} "
            f"msgs in {settings.antiflood_window}s).",
            parse_mode=ParseMode.HTML,
        )
        return

    arg = args[0].lower()
    if arg == "on":
        db.update_settings(chat.id, antiflood_enabled=True)
        await message.reply_text("Anti-flood enabled.")
    elif arg == "off":
        db.update_settings(chat.id, antiflood_enabled=False)
        await message.reply_text("Anti-flood disabled.")
    elif arg.isdigit() and int(arg) >= 2:
        db.update_settings(chat.id, antiflood_enabled=True, antiflood_limit=int(arg))
        await message.reply_text(f"Anti-flood set to {arg} messages.")
    else:
        await message.reply_text("Usage: /antiflood <on|off|N> (N >= 2)")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("antiflood", antiflood), group=_FLOOD_GROUP)
    app.add_handler(
        MessageHandler(filters.ALL & ~filters.COMMAND & ~filters.StatusUpdate.ALL, _check_flood),
        group=_FLOOD_GROUP + 1,
    )
