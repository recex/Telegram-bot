"""Warning system with configurable limits and auto-actions."""

from __future__ import annotations

from telegram import ChatPermissions, Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes

from ..utils import admin_required, get_db, group_only, is_admin, resolve_target

_WARN_GROUP = 2


@group_only
@admin_required
async def warn(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, reason = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    if await is_admin(chat, user_id, context):
        await message.reply_text("I can't warn an admin.")
        return

    db = get_db(context)
    settings = db.get_settings(chat.id)
    count = db.add_warn(chat.id, user_id, update.effective_user.id, reason)  # type: ignore[union-attr]
    limit = settings.warn_limit

    text = f"Warned {name or user_id} ({count}/{limit})."
    if reason:
        text += f"\nReason: {reason}"

    if count >= limit:
        action = settings.warn_action
        try:
            if action == "ban":
                await chat.ban_member(user_id)
                text += "\nLimit reached — user has been banned."
            elif action == "kick":
                await chat.ban_member(user_id)
                await chat.unban_member(user_id)
                text += "\nLimit reached — user has been kicked."
            elif action == "mute":
                await chat.restrict_member(user_id, permissions=ChatPermissions())
                text += "\nLimit reached — user has been muted."
        except TelegramError as exc:
            text += f"\nFailed to execute warn action ({action}): {exc}"
        db.reset_warns(chat.id, user_id)

    await message.reply_text(text, parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def unwarn(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    db = get_db(context)
    removed = db.remove_last_warn(chat.id, user_id)
    if removed:
        count = db.count_warns(chat.id, user_id)
        await message.reply_text(f"Removed last warn for {name or user_id}. Warns now: {count}.")
    else:
        await message.reply_text(f"{name or user_id} has no warnings.")


@group_only
async def warns(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        user = update.effective_user
        if user is None:
            return
        user_id = user.id
        name = user.full_name
    db = get_db(context)
    settings = db.get_settings(chat.id)
    count = db.count_warns(chat.id, user_id)
    await message.reply_text(
        f"{name or user_id} has {count}/{settings.warn_limit} warnings.",
        parse_mode=ParseMode.HTML,
    )


@group_only
@admin_required
async def resetwarns(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    db = get_db(context)
    cleared = db.reset_warns(chat.id, user_id)
    await message.reply_text(f"Cleared {cleared} warning(s) for {name or user_id}.")


@group_only
@admin_required
async def setwarnlimit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    if not args or not args[0].isdigit() or int(args[0]) < 1:
        await message.reply_text("Usage: /setwarnlimit <number> (minimum 1)")
        return
    db = get_db(context)
    db.update_settings(chat.id, warn_limit=int(args[0]))
    await message.reply_text(f"Warn limit set to {args[0]}.")


@group_only
@admin_required
async def setwarnaction(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    valid = ("ban", "kick", "mute")
    if not args or args[0].lower() not in valid:
        await message.reply_text(f"Usage: /setwarnaction <{'|'.join(valid)}>")
        return
    db = get_db(context)
    db.update_settings(chat.id, warn_action=args[0].lower())
    action = args[0].lower()
    await message.reply_text(
        f"Warn action set to <b>{action}</b>.", parse_mode=ParseMode.HTML
    )


def register(app: Application) -> None:
    for cmd, handler in [
        ("warn", warn),
        ("unwarn", unwarn),
        ("warns", warns),
        ("resetwarns", resetwarns),
        ("setwarnlimit", setwarnlimit),
        ("setwarnaction", setwarnaction),
    ]:
        app.add_handler(CommandHandler(cmd, handler), group=_WARN_GROUP)
