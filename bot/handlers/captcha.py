"""CAPTCHA verification for new members — press a button or be kicked."""

from __future__ import annotations

from telegram import (
    CallbackQuery,
    ChatPermissions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ChatMemberHandler,
    CommandHandler,
    ContextTypes,
)

from ..utils import admin_required, get_db, group_only

_CAPTCHA_GROUP = 6


async def _captcha_member_joined(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    member_update = update.chat_member
    if member_update is None:
        return
    old = member_update.old_chat_member
    new = member_update.new_chat_member
    if not (
        old.status in ("left", "kicked")
        and new.status in ("member", "restricted")
    ):
        return

    chat = member_update.chat
    user = new.user
    db = get_db(context)
    settings = db.get_settings(chat.id)
    if not settings.captcha_enabled:
        return

    try:
        await chat.restrict_member(user.id, permissions=ChatPermissions())
    except TelegramError:
        return

    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("I'm human", callback_data=f"captcha:{user.id}")]]
    )
    try:
        sent = await chat.send_message(
            f'<a href="tg://user?id={user.id}">{user.full_name}</a>, '
            "please press the button below to verify you are human. "
            f"You have {settings.captcha_timeout} seconds.",
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
    except TelegramError:
        return

    if context.job_queue is not None:
        context.job_queue.run_once(
            _captcha_timeout,
            settings.captcha_timeout,
            data={
                "chat_id": chat.id,
                "user_id": user.id,
                "message_id": sent.message_id,
            },
            name=f"captcha:{chat.id}:{user.id}",
        )


async def _captcha_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query: CallbackQuery | None = update.callback_query
    if query is None:
        return
    data = query.data or ""
    if not data.startswith("captcha:"):
        return
    expected_user_id = int(data.split(":")[1])
    user = query.from_user

    if user.id != expected_user_id:
        await query.answer("This button is not for you.", show_alert=True)
        return

    chat = update.effective_chat
    if chat is None:
        return

    job_name = f"captcha:{chat.id}:{user.id}"
    jobs = context.job_queue.get_jobs_by_name(job_name) if context.job_queue else []
    for job in jobs:
        job.schedule_removal()

    try:
        await chat.restrict_member(
            user.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_send_polls=True,
                can_invite_users=True,
            ),
        )
    except TelegramError:
        pass

    await query.answer("Verified! Welcome.")
    try:
        if query.message:
            await query.message.delete()
    except TelegramError:
        pass


async def _captcha_timeout(context: ContextTypes.DEFAULT_TYPE) -> None:
    data = context.job.data  # type: ignore[union-attr]
    chat_id = data["chat_id"]
    user_id = data["user_id"]
    message_id = data["message_id"]
    try:
        await context.bot.ban_member(chat_id, user_id)
        await context.bot.unban_member(chat_id, user_id)
    except TelegramError:
        pass
    try:
        await context.bot.delete_message(chat_id, message_id)
    except TelegramError:
        pass


@group_only
@admin_required
async def captcha_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None or message is None:
        return
    args = context.args
    db = get_db(context)

    if not args:
        settings = db.get_settings(chat.id)
        status = "ON" if settings.captcha_enabled else "OFF"
        await message.reply_text(
            f"Captcha is <b>{status}</b> (timeout: {settings.captcha_timeout}s).",
            parse_mode=ParseMode.HTML,
        )
        return

    arg = args[0].lower()
    if arg in ("on", "yes", "1"):
        db.update_settings(chat.id, captcha_enabled=True)
        await message.reply_text("Captcha enabled for new members.")
    elif arg in ("off", "no", "0"):
        db.update_settings(chat.id, captcha_enabled=False)
        await message.reply_text("Captcha disabled.")
    elif arg.isdigit() and int(arg) >= 10:
        db.update_settings(chat.id, captcha_enabled=True, captcha_timeout=int(arg))
        await message.reply_text(f"Captcha timeout set to {arg}s and enabled.")
    else:
        await message.reply_text("Usage: /captcha <on|off|timeout_seconds>")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("captcha", captcha_cmd), group=_CAPTCHA_GROUP)
    app.add_handler(
        ChatMemberHandler(_captcha_member_joined, ChatMemberHandler.CHAT_MEMBER),
        group=_CAPTCHA_GROUP,
    )
    app.add_handler(
        CallbackQueryHandler(_captcha_callback, pattern=r"^captcha:"),
        group=_CAPTCHA_GROUP,
    )
