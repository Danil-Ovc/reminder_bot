import asyncio
import datetime
import logging
import os
from logging.handlers import RotatingFileHandler
from scheduler import compute_next_fire

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher

from db import init_db, get_active_reminders, delete_reminder_by_id, update_reminder_time
from handlers import router

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
TOKEN = os.getenv("BOT_TOKEN")
print(f"DEBUG: значение переменной = {TOKEN!r}", flush=True)

# ---------- настройка логов ----------
logger = logging.getLogger("reminder_bot")
logger.setLevel(logging.INFO)

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# запись в файл (с ротацией: файл не растёт бесконечно)
file_handler = RotatingFileHandler(
    "bot.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8"
)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# дублирование в консоль — чтобы видеть события прямо в PyCharm
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

bot = Bot(token=TOKEN)
dp = Dispatcher()
dp.include_router(router)

async def reminder_loop(bot: Bot):
    while True:
        try:
            now = datetime.datetime.now(datetime.timezone.utc)
            for r in get_active_reminders():
                if r["time"] <= now:
                    await bot.send_message(r["chat_id"], f"⏰ Напоминаю: {r['task']}")
                    logger.info("Отправлено напоминание id=%s chat=%s", r["id"], r["chat_id"])
                    if r["repeat"]:
                        next_time = compute_next_fire(r["time"], r["repeat"])
                        if next_time:
                            update_reminder_time(r["id"], next_time)
                        else:
                            delete_reminder_by_id(r["id"])
                    else:
                        delete_reminder_by_id(r["id"])
        except Exception:
            logger.exception("Ошибка в цикле напоминаний")
        await asyncio.sleep(10)


async def main():
    init_db()
    active = get_active_reminders()
    logger.info("Найдено активных напоминаний: %s", len(active))
    logger.info("Бот запускается…")
    asyncio.create_task(reminder_loop(bot))
    try:
        await dp.start_polling(bot)
    finally:
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Остановка по Ctrl+C / кнопкой в PyCharm")







