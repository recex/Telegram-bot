"""Basic informational commands: /start, /help, /ping, /id."""

from __future__ import annotations

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes

from ..utils import user_mention

START_TEXT = (
    "Hi {mention}! I'm <b>Guardian</b>, a group moderation bot.\n\n"
    "Add me to a group and promote me to admin so I can keep it tidy.\n"
    "Use /help to see what I can do."
)

HELP_TEXT = """<b>Guardian — command reference</b>

<b>Admin actions</b> (reply to a user or pass an id/@username)
/ban /unban /kick /mute /unmute /promote /demote
/pin /unpin /purge — moderate messages
/info — show info about a user

<b>Warnings</b>
/warn — warn a user (auto-action at the limit)
/unwarn — remove a user's last warning
/warns — show a user's warning count
/resetwarns — clear a user's warnings
/setwarnlimit &lt;n&gt; — set the warn limit
/setwarnaction &lt;ban|kick|mute&gt;

<b>Filters</b>
/blacklist — list blacklisted words
/addblacklist &lt;word&gt; /rmblacklist &lt;word&gt;
/antilink &lt;on|off&gt; /antiflood &lt;on|off|N&gt;

<b>Notes</b>
/save &lt;name&gt; &lt;text&gt; /get &lt;name&gt; (or #name)
/notes — list notes /clear &lt;name&gt;

<b>Greetings &amp; rules</b>
/welcome &lt;on|off|text&gt; /goodbye &lt;on|off|text&gt;
/captcha &lt;on|off&gt; — verify new members
/rules /setrules &lt;text&gt;

<b>Misc</b>
/id — show chat/user ids
/ping — check the bot is alive
"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or update.effective_message is None:
        return
    await update.effective_message.reply_text(
        START_TEXT.format(mention=user_mention(user)), parse_mode=ParseMode.HTML
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message is None:
        return
    await update.effective_message.reply_text(HELP_TEXT, parse_mode=ParseMode.HTML)


async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message is None:
        return
    await update.effective_message.reply_text("Pong! I'm alive.")


async def chat_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    if message is None or chat is None or user is None:
        return
    lines = [f"Chat ID: <code>{chat.id}</code>", f"Your ID: <code>{user.id}</code>"]
    if message.reply_to_message and message.reply_to_message.from_user:
        replied = message.reply_to_message.from_user
        lines.append(f"Replied user ID: <code>{replied.id}</code>")
    await message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CommandHandler("id", chat_id))
