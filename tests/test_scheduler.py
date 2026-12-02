from datetime import datetime, timedelta, timezone

from scheduler import compute_next_fire

# 2 декабря 2026, 12:00 по UTC — это среда (weekday = 2)
WHEN = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def test_daily_adds_one_day():
    result = compute_next_fire(WHEN, "daily")
    assert result == WHEN + timedelta(days=1)


def test_weekly_same_day_moves_a_week():
    # среда (2) → «каждую среду» (weekly:2) — значит не сейчас, а через 7 дней
    result = compute_next_fire(WHEN, "weekly:2")
    assert result == WHEN + timedelta(days=7)


def test_weekly_ahead():
    # среда (2) → «каждую пятницу» (weekly:4) — через 2 дня
    result = compute_next_fire(WHEN, "weekly:4")
    assert result == WHEN + timedelta(days=2)


def test_weekly_wraps_around():
    # среда (2) → «каждый понедельник» (weekly:0) — по кругу: 5 дней
    result = compute_next_fire(WHEN, "weekly:0")
    assert result == WHEN + timedelta(days=5)


def test_no_repeat_returns_none():
    assert compute_next_fire(WHEN, None) is None
