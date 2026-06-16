"""Shared helpers: permission checks, target resolution and text utilities."""

from __future__ import annotations

import functools
import re
from collections.abc import Awaitable, Callable
from datetime import timedelta
from html import escape

from telegram import Chat, ChatMember, Update, User
from telegram.constants import ChatMemberStatus, ChatType
from telegram.error import TelegramError
from telegram.ext import ContextTypes

from .config import Config
from .database import Database

HandlerType = Callable[[Update, ContextTypes.DEFAULT_TYPE], Awaitable[None]]

_DURATION_RE = re.compile(r"^(\d+)\s*([smhdw])$", re.IGNORECASE)
_DURATION_UNITS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
    "w": 604800,
}

ADMIN_STATUSES = (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)


def get_db(context: ContextTypes.DEFAULT_TYPE) -> Database:
    return context.bot_data["db"]


def get_config(context: ContextTypes.DEFAULT_TYPE) -> Config:
    return context.bot_data["config"]


def parse_duration(text: str | None) -> timedelta | None:
    """Parse a compact duration like ``10m``, ``2h``, ``1d`` into a timedelta."""
    if not text:
        return None
    match = _DURATION_RE.match(text.strip())
    if not match:
        return None
    amount, unit = match.groups()
    seconds = int(amount) * _DURATION_UNITS[unit.lower()]
    if seconds <= 0:
        return None
    return timedelta(seconds=seconds)


def mention_html(user_id: int, name: str) -> str:
    """Build an HTML inline mention for a user."""
    return f'<a href="tg://user?id={user_id}">{escape(name)}</a>'


def user_mention(user: User) -> str:
    return mention_html(user.id, user.full_name)


def is_sudo(config: Config, user_id: int) -> bool:
    return user_id in config.sudo_users


async def is_admin(chat: Chat, user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Return True if the user is a chat admin/owner or a global sudo user."""
    if is_sudo(get_config(context), user_id):
        return True
    try:
        member: ChatMember = await chat.get_member(user_id)
    except TelegramError:
        return False
    return member.status in ADMIN_STATUSES


async def resolve_target(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> tuple[int | None, str | None, str | None]:
    """Resolve the target user of a moderation command.

    Returns ``(user_id, display_name, reason)``. The target may come from a
    replied-to message or from the first argument (numeric id or @username).
    """
    message = update.effective_message
    args = context.args or []

    if message is not None and message.reply_to_message:
        target = message.reply_to_message.from_user
        reason = " ".join(args).strip() or None
        if target is None:
            return None, None, reason
        return target.id, target.full_name, reason

    if not args:
        return None, None, None

    token = args[0]
    reason = " ".join(args[1:]).strip() or None

    if token.lstrip("-").isdigit():
        user_id = int(token)
        return user_id, str(user_id), reason

    if token.startswith("@"):
        username = token[1:]
        try:
            member = await context.bot.get_chat(f"@{username}")
        except TelegramError:
            return None, None, reason
        return member.id, member.full_name or username, reason

    return None, None, reason


def group_only(func: HandlerType) -> HandlerType:
    """Restrict a handler to group / supergroup chats."""

    @functools.wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat = update.effective_chat
        if chat is None or chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
            if update.effective_message:
                await update.effective_message.reply_text(
                    "This command only works inside groups."
                )
            return
        await func(update, context)

    return wrapper


def admin_required(func: HandlerType) -> HandlerType:
    """Ensure the invoking user is a chat admin (or sudo)."""

    @functools.wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat = update.effective_chat
        user = update.effective_user
        if chat is None or user is None:
            return
        if not await is_admin(chat, user.id, context):
            if update.effective_message:
                await update.effective_message.reply_text(
                    "You need to be an admin to use this command."
                )
            return
        await func(update, context)

    return wrapper
