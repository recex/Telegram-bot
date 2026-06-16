"""Word blacklist and anti-link filters."""

from __future__ import annotations

import re

from telegram import Update
from telegram.constants import ChatType, ParseMode
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from ..utils import admin_required, get_db, group_only, is_admin

_FILTER_GROUP = 8

_URL_RE = re.compile(
    r"https?://[^\s]+|(?:www\.)[^\s]+|t\.me/[^\s]+|telegram\.me/[^\s]+",
    re.IGNORECASE,
)


async def _check_blacklist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    user = update.effective_user
    message = update.effective_message
    if chat is None or user is None or message is None:
        return
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    if await is_admin(chat, user.id, context):
        return

    text = (message.text or message.caption or "").lower()
    if not text:
        return

    db = get_db(context)
    settings = db.get_settings(chat.id)

    # Anti-link
    if settings.antilink_enabled and _URL_RE.search(text):
        try:
            await message.delete()
            await chat.send_message(
                f"{user.full_name}, links are not allowed here.",
                parse_mode=ParseMode.HTML,
            )
        except TelegramError:
            pass
        return

    # Blacklist
    if settings.blacklist_enabled:
        words = db.list_blacklist(chat.id)
        for word in words:
            if word in text:
                try:
                    await message.delete()
                    await chat.send_message(
                        f"{user.full_name}, your message contained a blacklisted word.",
                        parse_mode=ParseMode.HTML,
                    )
                except TelegramError:
                    pass
                return


@group_only
@admin_required
async def blacklist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    db = get_db(context)
    words = db.list_blacklist(chat.id)
    if not words:
        await message.reply_text("No blacklisted words.")
        return
    listing = "\n".join(f"• <code>{w}</code>" for w in words)
    await message.reply_text(f"<b>Blacklisted words:</b>\n{listing}", parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def addblacklist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    if not args:
        await message.reply_text("Usage: /addblacklist <word or phrase>")
        return
    word = " ".join(args).strip()
    db = get_db(context)
    if db.add_blacklist(chat.id, word):
        await message.reply_text(
            f"Added <code>{word}</code> to blacklist.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await message.reply_text("That word is already blacklisted.")


@group_only
@admin_required
async def rmblacklist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    if not args:
        await message.reply_text("Usage: /rmblacklist <word or phrase>")
        return
    word = " ".join(args).strip()
    db = get_db(context)
    if db.remove_blacklist(chat.id, word):
        await message.reply_text(
            f"Removed <code>{word}</code> from blacklist.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await message.reply_text("That word is not on the blacklist.")


@group_only
@admin_required
async def antilink(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    db = get_db(context)
    if not args:
        settings = db.get_settings(chat.id)
        status = "ON" if settings.antilink_enabled else "OFF"
        await message.reply_text(f"Anti-link is <b>{status}</b>.", parse_mode=ParseMode.HTML)
        return
    arg = args[0].lower()
    if arg in ("on", "yes", "1"):
        db.update_settings(chat.id, antilink_enabled=True)
        await message.reply_text("Anti-link enabled.")
    elif arg in ("off", "no", "0"):
        db.update_settings(chat.id, antilink_enabled=False)
        await message.reply_text("Anti-link disabled.")
    else:
        await message.reply_text("Usage: /antilink <on|off>")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("blacklist", blacklist), group=_FILTER_GROUP)
    app.add_handler(CommandHandler("addblacklist", addblacklist), group=_FILTER_GROUP)
    app.add_handler(CommandHandler("rmblacklist", rmblacklist), group=_FILTER_GROUP)
    app.add_handler(CommandHandler("antilink", antilink), group=_FILTER_GROUP)
    app.add_handler(
        MessageHandler(
            (filters.TEXT | filters.CAPTION) & ~filters.COMMAND & ~filters.StatusUpdate.ALL,
            _check_blacklist,
        ),
        group=_FILTER_GROUP + 1,
    )
