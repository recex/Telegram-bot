"""Core admin moderation commands: ban, kick, mute, promote, demote, pin, purge."""

from __future__ import annotations

from datetime import datetime, timezone

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes

from ..utils import (
    admin_required,
    group_only,
    is_admin,
    parse_duration,
    resolve_target,
)

_MOD_GROUP = 1


@group_only
@admin_required
async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, reason = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    if await is_admin(chat, user_id, context):
        await message.reply_text("I can't ban an admin.")
        return
    try:
        await chat.ban_member(user_id)
    except TelegramError as exc:
        await message.reply_text(f"Failed to ban: {exc}")
        return
    text = f"Banned {name or str(user_id)}."
    if reason:
        text += f"\nReason: {reason}"
    await message.reply_text(text, parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    try:
        await chat.unban_member(user_id, only_if_banned=True)
    except TelegramError as exc:
        await message.reply_text(f"Failed to unban: {exc}")
        return
    await message.reply_text(f"Unbanned {name or user_id}.", parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def kick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, reason = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    if await is_admin(chat, user_id, context):
        await message.reply_text("I can't kick an admin.")
        return
    try:
        await chat.ban_member(user_id)
        await chat.unban_member(user_id)
    except TelegramError as exc:
        await message.reply_text(f"Failed to kick: {exc}")
        return
    text = f"Kicked {name or user_id}."
    if reason:
        text += f"\nReason: {reason}"
    await message.reply_text(text, parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, reason = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    if await is_admin(chat, user_id, context):
        await message.reply_text("I can't mute an admin.")
        return

    duration = parse_duration(reason.split()[0] if reason else None)
    until: datetime | None = None
    if duration is not None:
        until = datetime.now(timezone.utc) + duration
        reason = " ".join((reason or "").split()[1:]).strip() or None

    try:
        from telegram import ChatPermissions

        await chat.restrict_member(user_id, permissions=ChatPermissions(), until_date=until)
    except TelegramError as exc:
        await message.reply_text(f"Failed to mute: {exc}")
        return
    text = f"Muted {name or user_id}."
    if until:
        text += f" (until {until:%Y-%m-%d %H:%M} UTC)"
    if reason:
        text += f"\nReason: {reason}"
    await message.reply_text(text, parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    try:
        from telegram import ChatPermissions

        await chat.restrict_member(
            user_id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_send_polls=True,
                can_invite_users=True,
            ),
        )
    except TelegramError as exc:
        await message.reply_text(f"Failed to unmute: {exc}")
        return
    await message.reply_text(f"Unmuted {name or user_id}.", parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def promote(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    try:
        await chat.promote_member(
            user_id,
            can_delete_messages=True,
            can_restrict_members=True,
            can_pin_messages=True,
            can_invite_users=True,
            can_manage_chat=True,
        )
    except TelegramError as exc:
        await message.reply_text(f"Failed to promote: {exc}")
        return
    await message.reply_text(f"Promoted {name or user_id}.", parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def demote(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    try:
        await chat.promote_member(
            user_id,
            can_delete_messages=False,
            can_restrict_members=False,
            can_pin_messages=False,
            can_invite_users=False,
            can_manage_chat=False,
        )
    except TelegramError as exc:
        await message.reply_text(f"Failed to demote: {exc}")
        return
    await message.reply_text(f"Demoted {name or user_id}.", parse_mode=ParseMode.HTML)


@group_only
@admin_required
async def pin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None or message.reply_to_message is None:
        if message:
            await message.reply_text("Reply to a message to pin it.")
        return
    try:
        await message.reply_to_message.pin()
    except TelegramError as exc:
        await message.reply_text(f"Failed to pin: {exc}")
        return
    await message.reply_text("Pinned.")


@group_only
@admin_required
async def unpin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    try:
        if message.reply_to_message:
            await message.reply_to_message.unpin()
        else:
            await chat.unpin_all_messages()
    except TelegramError as exc:
        await message.reply_text(f"Failed to unpin: {exc}")
        return
    await message.reply_text("Unpinned.")


@group_only
@admin_required
async def purge(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Delete messages from the replied-to message up to this one."""
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    reply = message.reply_to_message
    if reply is None:
        await message.reply_text("Reply to the starting message of the purge range.")
        return
    msg_ids = list(range(reply.message_id, message.message_id + 1))
    deleted = 0
    for i in range(0, len(msg_ids), 100):
        batch = msg_ids[i : i + 100]
        try:
            result = await context.bot.delete_messages(chat_id=chat.id, message_ids=batch)
            if result:
                deleted += len(batch)
        except TelegramError:
            for mid in batch:
                try:
                    await context.bot.delete_message(chat_id=chat.id, message_id=mid)
                    deleted += 1
                except TelegramError:
                    pass
    try:
        sent = await chat.send_message(f"Purged {deleted} messages.")
        if context.job_queue is not None:
            context.job_queue.run_once(
                _delete_msg, 5, data={"chat_id": chat.id, "message_id": sent.message_id}
            )
    except TelegramError:
        pass


async def _delete_msg(context: ContextTypes.DEFAULT_TYPE) -> None:
    data = context.job.data  # type: ignore[union-attr]
    try:
        await context.bot.delete_message(chat_id=data["chat_id"], message_id=data["message_id"])
    except TelegramError:
        pass


@group_only
@admin_required
async def info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    user_id, name, _ = await resolve_target(update, context)
    if user_id is None:
        await message.reply_text("Reply to a user or pass a user id / @username.")
        return
    try:
        member = await chat.get_member(user_id)
    except TelegramError:
        await message.reply_text("Could not fetch info for that user.")
        return
    user = member.user
    lines = [
        "<b>User info</b>",
        f"ID: <code>{user.id}</code>",
        f"Name: {user.full_name}",
    ]
    if user.username:
        lines.append(f"Username: @{user.username}")
    lines.append(f"Status: {member.status}")
    await message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


def register(app: Application) -> None:
    for cmd, handler in [
        ("ban", ban),
        ("unban", unban),
        ("kick", kick),
        ("mute", mute),
        ("unmute", unmute),
        ("promote", promote),
        ("demote", demote),
        ("pin", pin),
        ("unpin", unpin),
        ("purge", purge),
        ("info", info),
    ]:
        app.add_handler(CommandHandler(cmd, handler), group=_MOD_GROUP)
