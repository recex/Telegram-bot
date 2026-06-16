"""Notes system — save, retrieve and list custom text notes per chat."""

from __future__ import annotations

from html import escape

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from ..utils import admin_required, get_db, group_only

_NOTES_GROUP = 4


@group_only
@admin_required
async def save(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    args = context.args
    if not args or len(args) < 2:
        await message.reply_text("Usage: /save <name> <content>")
        return
    name = args[0]
    content = " ".join(args[1:])
    db = get_db(context)
    db.set_note(chat.id, name, content)
    await message.reply_text(f"Note <code>{escape(name)}</code> saved.", parse_mode=ParseMode.HTML)


@group_only
async def get_note_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    args = context.args
    if not args:
        await message.reply_text("Usage: /get <name>")
        return
    name = args[0]
    db = get_db(context)
    content = db.get_note(chat.id, name)
    if content is None:
        await message.reply_text(
            f"Note <code>{escape(name)}</code> not found.",
            parse_mode=ParseMode.HTML,
        )
        return
    await message.reply_text(content, parse_mode=ParseMode.HTML)


@group_only
async def notes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    db = get_db(context)
    names = db.list_notes(chat.id)
    if not names:
        await message.reply_text("No notes saved.")
        return
    listing = "\n".join(f"• <code>{escape(n)}</code>" for n in names)
    await message.reply_text(f"<b>Notes:</b>\n{listing}", parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    args = context.args
    if not args:
        await message.reply_text("Usage: /clear <name>")
        return
    name = args[0]
    db = get_db(context)
    if db.delete_note(chat.id, name):
        await message.reply_text(
            f"Note <code>{escape(name)}</code> deleted.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await message.reply_text(
            f"Note <code>{escape(name)}</code> not found.",
            parse_mode=ParseMode.HTML,
        )


async def _hashtag_trigger(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Respond to messages starting with ``#notename``."""
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    text = (message.text or "").strip()
    if not text.startswith("#"):
        return
    name = text[1:].split()[0].lower()
    if not name:
        return
    db = get_db(context)
    content = db.get_note(chat.id, name)
    if content is not None:
        await message.reply_text(content, parse_mode=ParseMode.HTML)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("save", save), group=_NOTES_GROUP)
    app.add_handler(CommandHandler("get", get_note_cmd), group=_NOTES_GROUP)
    app.add_handler(CommandHandler("notes", notes), group=_NOTES_GROUP)
    app.add_handler(CommandHandler("clear", clear), group=_NOTES_GROUP)
    app.add_handler(
        MessageHandler(filters.TEXT & filters.Regex(r"^#\w+"), _hashtag_trigger),
        group=_NOTES_GROUP + 1,
    )
