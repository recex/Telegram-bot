"""Tests for bot.utils module."""

from __future__ import annotations

from datetime import timedelta

from bot.config import Config
from bot.utils import is_sudo, mention_html, parse_duration


class TestParseDuration:
    def test_minutes(self):
        assert parse_duration("10m") == timedelta(minutes=10)

    def test_hours(self):
        assert parse_duration("2h") == timedelta(hours=2)

    def test_days(self):
        assert parse_duration("1d") == timedelta(days=1)

    def test_weeks(self):
        assert parse_duration("1w") == timedelta(weeks=1)

    def test_seconds(self):
        assert parse_duration("30s") == timedelta(seconds=30)

    def test_none(self):
        assert parse_duration(None) is None

    def test_invalid(self):
        assert parse_duration("abc") is None

    def test_empty(self):
        assert parse_duration("") is None


class TestMentionHtml:
    def test_basic(self):
        result = mention_html(123, "Alice")
        assert result == '<a href="tg://user?id=123">Alice</a>'

    def test_escaping(self):
        result = mention_html(1, "<b>bold</b>")
        assert "&lt;b&gt;" in result


class TestIsSudo:
    def test_true(self):
        cfg = Config(bot_token="x", sudo_users=frozenset({42}))
        assert is_sudo(cfg, 42)

    def test_false(self):
        cfg = Config(bot_token="x", sudo_users=frozenset({42}))
        assert not is_sudo(cfg, 99)
