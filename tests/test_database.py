"""Tests for bot.database module."""

from __future__ import annotations

import pytest

from bot.database import Database


@pytest.fixture()
def db(tmp_path):
    return Database(f"sqlite:///{tmp_path / 'test.db'}")


class TestSettings:
    def test_default_settings(self, db: Database):
        s = db.get_settings(1)
        assert s.chat_id == 1
        assert s.welcome_enabled is True
        assert s.warn_limit == 3

    def test_update_settings(self, db: Database):
        db.update_settings(1, warn_limit=5, warn_action="mute")
        s = db.get_settings(1)
        assert s.warn_limit == 5
        assert s.warn_action == "mute"

    def test_update_bad_field(self, db: Database):
        with pytest.raises(AttributeError):
            db.update_settings(1, nonexistent_field=True)


class TestWarns:
    def test_add_and_count(self, db: Database):
        assert db.count_warns(1, 100) == 0
        count = db.add_warn(1, 100, admin_id=200, reason="spam")
        assert count == 1
        assert db.count_warns(1, 100) == 1

    def test_reset(self, db: Database):
        db.add_warn(1, 100, admin_id=200, reason=None)
        db.add_warn(1, 100, admin_id=200, reason=None)
        cleared = db.reset_warns(1, 100)
        assert cleared == 2
        assert db.count_warns(1, 100) == 0

    def test_remove_last(self, db: Database):
        db.add_warn(1, 100, admin_id=200, reason="r1")
        db.add_warn(1, 100, admin_id=200, reason="r2")
        assert db.remove_last_warn(1, 100) is True
        assert db.count_warns(1, 100) == 1

    def test_remove_last_empty(self, db: Database):
        assert db.remove_last_warn(1, 100) is False


class TestBlacklist:
    def test_add_list_remove(self, db: Database):
        assert db.add_blacklist(1, "spam") is True
        assert db.add_blacklist(1, "spam") is False
        assert db.list_blacklist(1) == ["spam"]
        assert db.remove_blacklist(1, "spam") is True
        assert db.list_blacklist(1) == []

    def test_add_empty(self, db: Database):
        assert db.add_blacklist(1, "  ") is False


class TestNotes:
    def test_set_get_list_delete(self, db: Database):
        db.set_note(1, "greet", "Hello!")
        assert db.get_note(1, "greet") == "Hello!"
        assert db.list_notes(1) == ["greet"]
        assert db.delete_note(1, "greet") is True
        assert db.get_note(1, "greet") is None

    def test_overwrite(self, db: Database):
        db.set_note(1, "faq", "old")
        db.set_note(1, "faq", "new")
        assert db.get_note(1, "faq") == "new"

    def test_delete_nonexistent(self, db: Database):
        assert db.delete_note(1, "nope") is False
