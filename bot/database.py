"""Database engine, session management and high-level data access helpers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base, BlacklistWord, ChatSettings, Note, Warn


class Database:
    """Thin wrapper around a SQLAlchemy engine with domain helpers."""

    def __init__(self, url: str = "sqlite:///guardian.db") -> None:
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine: Engine = create_engine(url, future=True, connect_args=connect_args)
        self._session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.create_all()

    def create_all(self) -> None:
        Base.metadata.create_all(self.engine)

    @contextmanager
    def session(self) -> Iterator[Session]:
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # ----- Chat settings -------------------------------------------------
    def get_settings(self, chat_id: int) -> ChatSettings:
        with self.session() as s:
            settings = s.get(ChatSettings, chat_id)
            if settings is None:
                settings = ChatSettings(chat_id=chat_id)
                s.add(settings)
                s.flush()
            s.expunge(settings)
            return settings

    def update_settings(self, chat_id: int, **fields) -> ChatSettings:
        with self.session() as s:
            settings = s.get(ChatSettings, chat_id)
            if settings is None:
                settings = ChatSettings(chat_id=chat_id)
                s.add(settings)
            for key, value in fields.items():
                if not hasattr(settings, key):
                    raise AttributeError(f"ChatSettings has no field {key!r}")
                setattr(settings, key, value)
            s.flush()
            s.expunge(settings)
            return settings

    # ----- Warns ---------------------------------------------------------
    def add_warn(self, chat_id: int, user_id: int, admin_id: int, reason: str | None) -> int:
        with self.session() as s:
            s.add(Warn(chat_id=chat_id, user_id=user_id, admin_id=admin_id, reason=reason))
            s.flush()
            return self._count_warns(s, chat_id, user_id)

    def count_warns(self, chat_id: int, user_id: int) -> int:
        with self.session() as s:
            return self._count_warns(s, chat_id, user_id)

    @staticmethod
    def _count_warns(s: Session, chat_id: int, user_id: int) -> int:
        stmt = select(func.count()).select_from(Warn).where(
            Warn.chat_id == chat_id, Warn.user_id == user_id
        )
        return int(s.execute(stmt).scalar_one())

    def reset_warns(self, chat_id: int, user_id: int) -> int:
        with self.session() as s:
            count = self._count_warns(s, chat_id, user_id)
            s.execute(delete(Warn).where(Warn.chat_id == chat_id, Warn.user_id == user_id))
            return count

    def remove_last_warn(self, chat_id: int, user_id: int) -> bool:
        with self.session() as s:
            stmt = (
                select(Warn)
                .where(Warn.chat_id == chat_id, Warn.user_id == user_id)
                .order_by(Warn.id.desc())
                .limit(1)
            )
            warn = s.execute(stmt).scalar_one_or_none()
            if warn is None:
                return False
            s.delete(warn)
            return True

    # ----- Blacklist -----------------------------------------------------
    def add_blacklist(self, chat_id: int, word: str) -> bool:
        word = word.strip().lower()
        if not word:
            return False
        with self.session() as s:
            exists = s.execute(
                select(BlacklistWord).where(
                    BlacklistWord.chat_id == chat_id, BlacklistWord.word == word
                )
            ).scalar_one_or_none()
            if exists:
                return False
            s.add(BlacklistWord(chat_id=chat_id, word=word))
            return True

    def remove_blacklist(self, chat_id: int, word: str) -> bool:
        word = word.strip().lower()
        with self.session() as s:
            result = s.execute(
                delete(BlacklistWord).where(
                    BlacklistWord.chat_id == chat_id, BlacklistWord.word == word
                )
            )
            return result.rowcount > 0

    def list_blacklist(self, chat_id: int) -> list[str]:
        with self.session() as s:
            rows = s.execute(
                select(BlacklistWord.word)
                .where(BlacklistWord.chat_id == chat_id)
                .order_by(BlacklistWord.word)
            ).scalars()
            return list(rows)

    # ----- Notes ---------------------------------------------------------
    def set_note(self, chat_id: int, name: str, content: str) -> None:
        name = name.strip().lower()
        with self.session() as s:
            note = s.execute(
                select(Note).where(Note.chat_id == chat_id, Note.name == name)
            ).scalar_one_or_none()
            if note is None:
                s.add(Note(chat_id=chat_id, name=name, content=content))
            else:
                note.content = content

    def get_note(self, chat_id: int, name: str) -> str | None:
        name = name.strip().lower()
        with self.session() as s:
            return s.execute(
                select(Note.content).where(Note.chat_id == chat_id, Note.name == name)
            ).scalar_one_or_none()

    def delete_note(self, chat_id: int, name: str) -> bool:
        name = name.strip().lower()
        with self.session() as s:
            result = s.execute(
                delete(Note).where(Note.chat_id == chat_id, Note.name == name)
            )
            return result.rowcount > 0

    def list_notes(self, chat_id: int) -> list[str]:
        with self.session() as s:
            rows = s.execute(
                select(Note.name).where(Note.chat_id == chat_id).order_by(Note.name)
            ).scalars()
            return list(rows)
