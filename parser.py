import dateparser
from datetime import datetime, timezone
import pytz

LOCAL_TZ = pytz.timezone("Europe/Moscow")


def _get_settings():
    """Настройки создаются при каждом вызове, чтобы RELATIVE_BASE
    всегда был актуальным текущим временем, а не временем запуска бота."""
    return {
        "PREFER_DATES_FROM": "future",
        "RETURN_AS_TIMEZONE_AWARE": False,
        "RELATIVE_BASE": datetime.now(),
    }


# номер дня недели → как его напишет человек
WEEKDAYS = {
    "понедельник": 0, "вторник": 1, "среда": 2, "среду": 2,
    "четверг": 3, "пятница": 4, "пятницу": 4,
    "суббота": 5, "субботу": 5, "воскресенье": 6,
}

import re

REPEAT_PREFIX = re.compile(
    r"^кажд(ый|ую)\s+(\S+)\s*",
    re.IGNORECASE,
)


def detect_repeat(text: str) -> tuple[str | None, str]:
    """Ищет в начале фразы 'каждый день' или 'каждый <день недели>'.
    Возвращает (метка повтора, текст без префикса)."""
    m = REPEAT_PREFIX.match(text)
    if not m:
        return None, text

    word = m.group(2).lower()
    if word == "день":
        return "daily", text[m.end():]
    if word in WEEKDAYS:
        return f"weekly:{WEEKDAYS[word]}", text[m.end():]

    return None, text


def parse_reminder(text: str, tz_name: str = "Europe/Moscow"):
    """Возвращает (момент в UTC, текст задачи, метка повтора) или None."""
    tz = pytz.timezone(tz_name)

    repeat, text = detect_repeat(text)

    words = text.split()
    if not words:
        return None

    # «сейчас» в поясе пользователя, без метки пояса (наивное)
    now_local = datetime.now(tz).replace(tzinfo=None)
    settings = {
        "PREFER_DATES_FROM": "future",
        "RETURN_AS_TIMEZONE_AWARE": False,
        "RELATIVE_BASE": now_local,
    }

    for i in range(len(words), 0, -1):
        fragment = " ".join(words[:i])
        try:
            when = dateparser.parse(fragment, languages=["ru"], settings=settings)
        except Exception:
            continue

        if when is None:
            continue

        if when.tzinfo is not None:
            when = when.replace(tzinfo=None)

        if when > now_local:
            task_words = words[i:]
            if not task_words:
                return None
            when = when.replace(second=0, microsecond=0)
            if when <= now_local:
                continue
            when_utc = tz.localize(when).astimezone(timezone.utc)
            return when_utc, " ".join(task_words), repeat

    return None


