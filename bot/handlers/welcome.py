"""Welcome and goodbye messages for new/departing members."""

from __future__ import annotations

from html import escape

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import Application, ChatMemberHandler, CommandHandler, ContextTypes

from ..utils import admin_required, get_db, group_only

DEFAULT_WELCOME = (
    "Welcome to {chat_name}, {mention}! Please read the /rules and behave."
)
DEFAULT_GOODBYE = "Goodbye {name} — we'll miss you!"


def _format_greeting(template: str, chat_name: str, user_id: int, full_name: str) -> str:
    mention = f'<a href="tg://user?id={user_id}">{escape(full_name)}</a>'
    return (
        template.replace("{mention}", mention)
        .replace("{name}", escape(full_name))
        .replace("{chat_name}", escape(chat_name))
        .replace("{id}", str(user_id))
    )


async def _member_update(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    member_update = update.chat_member
    if member_update is None:
        return
    chat = member_update.chat
    old = member_update.old_chat_member
    new = member_update.new_chat_member
    db = get_db(context)
    settings = db.get_settings(chat.id)

    joined = (
        old.status in ("left", "kicked")
        and new.status in ("member", "restricted")
    )
    left = (
        old.status in ("member", "restricted", "administrator", "creator")
        and new.status in ("left", "kicked")
    )

    user = new.user

    if joined and settings.welcome_enabled:
        template = settings.welcome_message or DEFAULT_WELCOME
        text = _format_greeting(template, chat.effective_name or "", user.id, user.full_name)
        try:
            await chat.send_message(text, parse_mode=ParseMode.HTML)
        except TelegramError:
            pass

    elif left and settings.goodbye_enabled:
        template = settings.goodbye_message or DEFAULT_GOODBYE
        text = _format_greeting(template, chat.effective_name or "", user.id, user.full_name)
        try:
            await chat.send_message(text, parse_mode=ParseMode.HTML)
        except TelegramError:
            pass


@group_only
@admin_required
async def welcome_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    db = get_db(context)

    if not args:
        settings = db.get_settings(chat.id)
        status = "ON" if settings.welcome_enabled else "OFF"
        tmpl = settings.welcome_message or DEFAULT_WELCOME
        await message.reply_text(
            f"Welcome is <b>{status}</b>.\nTemplate:\n<code>{escape(tmpl)}</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    arg = args[0].lower()
    if arg in ("on", "yes", "1"):
        db.update_settings(chat.id, welcome_enabled=True)
        await message.reply_text("Welcome messages enabled.")
    elif arg in ("off", "no", "0"):
        db.update_settings(chat.id, welcome_enabled=False)
        await message.reply_text("Welcome messages disabled.")
    else:
        text = " ".join(args)
        db.update_settings(chat.id, welcome_enabled=True, welcome_message=text)
        await message.reply_text("Welcome message updated and enabled.")


@group_only
@admin_required
async def goodbye_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    db = get_db(context)

    if not args:
        settings = db.get_settings(chat.id)
        status = "ON" if settings.goodbye_enabled else "OFF"
        tmpl = settings.goodbye_message or DEFAULT_GOODBYE
        await message.reply_text(
            f"Goodbye is <b>{status}</b>.\nTemplate:\n<code>{escape(tmpl)}</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    arg = args[0].lower()
    if arg in ("on", "yes", "1"):
        db.update_settings(chat.id, goodbye_enabled=True)
        await message.reply_text("Goodbye messages enabled.")
    elif arg in ("off", "no", "0"):
        db.update_settings(chat.id, goodbye_enabled=False)
        await message.reply_text("Goodbye messages disabled.")
    else:
        text = " ".join(args)
        db.update_settings(chat.id, goodbye_enabled=True, goodbye_message=text)
        await message.reply_text("Goodbye message updated and enabled.")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("welcome", welcome_cmd))
    app.add_handler(CommandHandler("goodbye", goodbye_cmd))
    app.add_handler(ChatMemberHandler(_member_update, ChatMemberHandler.CHAT_MEMBER))
