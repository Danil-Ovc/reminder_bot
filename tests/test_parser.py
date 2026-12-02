from datetime import datetime, timedelta, timezone

from parser import parse_reminder, detect_repeat


def test_no_text_returns_none():
    assert parse_reminder("") is None


def test_garbage_returns_none():
    assert parse_reminder("??%$#") is None


def test_no_task_returns_none():
    # есть время, но нет текста задачи — должно быть отклонено
    assert parse_reminder("завтра в 9:00") is None


def test_past_time_returns_none():
    assert parse_reminder("вчера в 9:00 привет") is None


def test_detect_repeat_daily():
    repeat, rest = detect_repeat("каждый день в 9:00 выпить таблетки")
    assert repeat == "daily"
    assert rest == "в 9:00 выпить таблетки"


def test_detect_repeat_weekday():
    repeat, rest = detect_repeat("каждый понедельник в 18:00 вынести мусор")
    assert repeat == "weekly:0"
    assert rest == "в 18:00 вынести мусор"


def test_detect_repeat_absent():
    repeat, rest = detect_repeat("завтра в 9:00 купить молоко")
    assert repeat is None
    assert rest == "завтра в 9:00 купить молоко"


def test_relative_time_in_future_and_task_extracted():
    before = datetime.now(timezone.utc)
    result = parse_reminder("через 3 минуты проверка тестов")
    assert result is not None

    when_utc, task, repeat = result
    after = datetime.now(timezone.utc)
    # время должно быть примерно now + 3 минуты (допуск 1 минута на скорость машины)
    assert before + timedelta(minutes=2) <= when_utc <= after + timedelta(minutes=4)
    assert task == "проверка тестов"
    assert repeat is None


def test_reminder_time_is_aware_utc():
    result = parse_reminder("завтра в 9:00 купить молоко")
    when_utc, task, repeat = result
    assert when_utc.tzinfo is not None          # время с поясом
    assert when_utc.utcoffset() == timedelta(0)  # и это именно UTC
