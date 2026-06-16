"""SQLAlchemy ORM models for persistent bot state."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class ChatSettings(Base):
    """Per-chat configuration."""

    __tablename__ = "chat_settings"

    chat_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    welcome_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    welcome_message: Mapped[str | None] = mapped_column(Text, default=None)
    goodbye_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    goodbye_message: Mapped[str | None] = mapped_column(Text, default=None)
    rules: Mapped[str | None] = mapped_column(Text, default=None)

    captcha_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    captcha_timeout: Mapped[int] = mapped_column(Integer, default=120)

    antiflood_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    antiflood_limit: Mapped[int] = mapped_column(Integer, default=6)
    antiflood_window: Mapped[int] = mapped_column(Integer, default=7)

    antilink_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    blacklist_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    warn_limit: Mapped[int] = mapped_column(Integer, default=3)
    warn_action: Mapped[str] = mapped_column(String(16), default="ban")  # ban|kick|mute

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Warn(Base):
    """A single warning issued to a user in a chat."""

    __tablename__ = "warns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    reason: Mapped[str | None] = mapped_column(Text, default=None)
    admin_id: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class BlacklistWord(Base):
    """A blacklisted trigger word/phrase for a chat."""

    __tablename__ = "blacklist_words"
    __table_args__ = (UniqueConstraint("chat_id", "word", name="uq_blacklist_chat_word"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, index=True)
    word: Mapped[str] = mapped_column(String(255))


class Note(Base):
    """A saved note/filter that can be retrieved by name."""

    __tablename__ = "notes"
    __table_args__ = (UniqueConstraint("chat_id", "name", name="uq_note_chat_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, index=True)
    name: Mapped[str] = mapped_column(String(64))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
