import datetime


def compute_next_fire(when_utc: datetime.datetime, repeat: str):
    """Считает следующий момент срабатывания для повторяющегося напоминания."""
    if repeat == "daily":
        return when_utc + datetime.timedelta(days=1)
    if repeat and repeat.startswith("weekly:"):
        weekday = int(repeat.split(":")[1])
        days_ahead = (weekday - when_utc.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        return when_utc + datetime.timedelta(days=days_ahead)
    return None
