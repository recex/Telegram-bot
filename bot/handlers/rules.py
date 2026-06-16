"""Chat rules — set and display group rules."""

from __future__ import annotations

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes

from ..utils import admin_required, get_db, group_only

_RULES_GROUP = 3


@group_only
async def rules(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    db = get_db(context)
    settings = db.get_settings(chat.id)
    if not settings.rules:
        await message.reply_text("No rules have been set for this chat yet.")
        return
    await message.reply_text(settings.rules, parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def setrules(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    if not args:
        await message.reply_text("Usage: /setrules <rules text>")
        return
    text = " ".join(args)
    db = get_db(context)
    db.update_settings(chat.id, rules=text)
    await message.reply_text("Rules updated.")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("rules", rules), group=_RULES_GROUP)
    app.add_handler(CommandHandler("setrules", setrules), group=_RULES_GROUP)
