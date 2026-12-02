import sqlite3
from datetime import datetime, timezone

DB_NAME = "reminder.db"
DEFAULT_TZ = "Europe/Moscow"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            time TEXT NOT NULL,
            sent INTEGER DEFAULT 0,
            repeat TEXT
        )
    """)
    conn.commit()
    try:
        cur.execute("ALTER TABLE reminders ADD COLUMN repeat TEXT")
        conn.commit()
    except sqlite3.OperationalError:
        pass  # колонка уже есть — это нормально

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            chat_id INTEGER PRIMARY KEY,
            timezone TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def add_reminder(chat_id: int, task: str, time_dt: datetime, repeat: str | None = None):
    time_utc = time_dt.astimezone(timezone.utc)
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO reminders (chat_id, task, time, sent, repeat) VALUES (?, ?, ?, ?, ?)",
        (chat_id, task, time_utc.isoformat(), 0, repeat)
    )
    conn.commit()
    conn.close()


def get_active_reminders(chat_id: int | None = None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    if chat_id is None:
        cur.execute(
            "SELECT id, chat_id, task, time, repeat FROM reminders WHERE sent = 0 ORDER BY time"
        )
    else:
        cur.execute(
            "SELECT id, chat_id, task, time, repeat FROM reminders "
            "WHERE sent = 0 AND chat_id = ? ORDER BY time",
            (chat_id,)
        )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": rid, "chat_id": cid, "task": task,
            "time": datetime.fromisoformat(time_str), "repeat": repeat,
        }
        for rid, cid, task, time_str, repeat in rows
    ]


def delete_reminder_by_id(reminder_id: int):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()


def update_reminder_time(reminder_id: int, new_time_utc: datetime):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "UPDATE reminders SET time = ? WHERE id = ?",
        (new_time_utc.isoformat(), reminder_id)
    )
    conn.commit()
    conn.close()


# ---------- пользователи ----------

def get_user_tz(chat_id: int) -> str:
    """Возвращает имя пояса пользователя. Если он не настраивал — Москву."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT timezone FROM users WHERE chat_id = ?", (chat_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else DEFAULT_TZ


def set_user_tz(chat_id: int, tz_name: str):
    """Записывает пояс пользователя. INSERT OR REPLACE = «создай или перезапиши»."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO users (chat_id, timezone) VALUES (?, ?)",
        (chat_id, tz_name)
    )
    conn.commit()
    conn.close()

