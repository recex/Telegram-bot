"""Tests for bot.config module."""

from __future__ import annotations

import pytest

from bot.config import Config, _parse_int_set


class TestParseIntSet:
    def test_empty(self):
        assert _parse_int_set(None) == frozenset()
        assert _parse_int_set("") == frozenset()

    def test_single(self):
        assert _parse_int_set("123") == frozenset({123})

    def test_multiple(self):
        assert _parse_int_set("1,2,3") == frozenset({1, 2, 3})

    def test_with_spaces(self):
        assert _parse_int_set(" 10 , 20 , 30 ") == frozenset({10, 20, 30})

    def test_invalid_raises(self):
        with pytest.raises(ValueError, match="Invalid user id"):
            _parse_int_set("abc")


class TestConfig:
    def test_from_env_missing_token(self, monkeypatch):
        monkeypatch.delenv("BOT_TOKEN", raising=False)
        with pytest.raises(RuntimeError, match="BOT_TOKEN is not set"):
            Config.from_env()

    def test_from_env_defaults(self, monkeypatch):
        monkeypatch.setenv("BOT_TOKEN", "test:token")
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.delenv("LOG_LEVEL", raising=False)
        monkeypatch.delenv("SUDO_USERS", raising=False)
        cfg = Config.from_env()
        assert cfg.bot_token == "test:token"
        assert cfg.database_url == "sqlite:///guardian.db"
        assert cfg.log_level == "INFO"
        assert cfg.sudo_users == frozenset()

    def test_from_env_custom(self, monkeypatch):
        monkeypatch.setenv("BOT_TOKEN", "test:token")
        monkeypatch.setenv("DATABASE_URL", "sqlite:///custom.db")
        monkeypatch.setenv("LOG_LEVEL", "debug")
        monkeypatch.setenv("SUDO_USERS", "111,222")
        cfg = Config.from_env()
        assert cfg.database_url == "sqlite:///custom.db"
        assert cfg.log_level == "DEBUG"
        assert cfg.sudo_users == frozenset({111, 222})
