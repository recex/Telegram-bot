# Guardian Bot 🛡️

A feature-rich **Telegram group moderation bot** built with [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) v21 (async) and SQLAlchemy.

## Features

| Module | Description |
|--------|-------------|
| **Admin** | `/ban`, `/unban`, `/kick`, `/mute`, `/unmute`, `/promote`, `/demote`, `/pin`, `/unpin`, `/purge`, `/info` |
| **Warns** | `/warn`, `/unwarn`, `/warns`, `/resetwarns` — configurable limit & action (`ban`/`kick`/`mute`) |
| **Anti-flood** | Auto-mute users who send too many messages in a short window |
| **Blacklist** | Delete messages containing blacklisted words |
| **Anti-link** | Auto-delete messages containing URLs |
| **Welcome/Goodbye** | Customizable greeting messages with placeholders (`{mention}`, `{name}`, `{chat_name}`, `{id}`) |
| **Captcha** | Inline-button verification for new members — kick on timeout |
| **Notes** | Save and retrieve text snippets via `/save`, `/get`, or `#notename` |
| **Rules** | `/rules` and `/setrules` for group rules |

## Quick Start

### 1. Create a bot

Talk to [@BotFather](https://t.me/BotFather) on Telegram and run `/newbot` to get a **token**.

### 2. Clone & configure

```bash
git clone https://github.com/recex/telegram-guardian-bot.git
cd telegram-guardian-bot
cp .env.example .env
# Edit .env and paste your BOT_TOKEN
```

### 3a. Run with Python

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m bot
```

### 3b. Run with Docker

```bash
docker compose up -d --build
```

### 3c. Run on Termux (Android)

```bash
pkg update && pkg install python git
git clone https://github.com/recex/telegram-guardian-bot.git
cd telegram-guardian-bot
pip install -r requirements.txt
cp .env.example .env
# Edit .env: nano .env
python -m bot
```

> **Tip:** use `tmux` or `nohup` to keep the bot running after you close Termux.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `BOT_TOKEN` | *(required)* | Telegram bot token from BotFather |
| `DATABASE_URL` | `sqlite:///guardian.db` | SQLAlchemy DB URL |
| `SUDO_USERS` | *(empty)* | Comma-separated Telegram user IDs with global admin |
| `LOG_LEVEL` | `INFO` | Python logging level |

## Adding the Bot to a Group

1. Add **@YourBotUsername** to the group.
2. Promote it to **admin** with at least: delete messages, restrict members, pin messages, invite users.
3. (Recommended) Also enable **"Group Privacy"** → OFF in BotFather settings so the bot can read all messages for filters.

## Development

```bash
pip install -r requirements-dev.txt
ruff check bot/ tests/
pytest -v
```

## Project Structure

```
bot/
├── __main__.py        # Entrypoint
├── config.py          # Environment configuration
├── database.py        # SQLAlchemy engine & data-access layer
├── models.py          # ORM models
├── utils.py           # Permission checks, target resolution
└── handlers/
    ├── admin.py       # Ban, kick, mute, promote, purge …
    ├── warns.py       # Warning system
    ├── antiflood.py   # Flood detection
    ├── filters_words.py # Blacklist & anti-link
    ├── welcome.py     # Join/leave greetings
    ├── captcha.py     # Button-based CAPTCHA
    ├── notes.py       # Saved notes / #hashtag triggers
    ├── rules.py       # Group rules
    └── basic.py       # /start, /help, /ping, /id
```

## License

[MIT](LICENSE)
