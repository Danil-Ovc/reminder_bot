import logging

import pytz

from aiogram import Router, types
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup

from db import (
    get_active_reminders, delete_reminder_by_id, add_reminder,
    get_user_tz, set_user_tz,
)
from parser import parse_reminder

logger = logging.getLogger("reminder_bot")

router = Router()

REPEAT_LABELS = {
    "daily": "каждый день",
    "weekly:0": "каждый понедельник",
    "weekly:1": "каждый вторник",
    "weekly:2": "каждую среду",
    "weekly:3": "каждый четверг",
    "weekly:4": "каждую пятницу",
    "weekly:5": "каждую субботу",
    "weekly:6": "каждое воскресенье",
}


def fmt(when_utc, tz_name: str) -> str:
    return when_utc.astimezone(pytz.timezone(tz_name)).__format__("%d.%m.%Y в %H:%M")


def build_list(user_tz: str, reminders: list[dict]) -> tuple[str, InlineKeyboardMarkup | None]:
    lines = []
    buttons_row = []
    for r in reminders:
        repeat_mark = f" ({REPEAT_LABELS[r['repeat']]})" if r["repeat"] else ""
        lines.append(f"{fmt(r['time'], user_tz)}{repeat_mark} — {r['task']}")
        buttons_row.append(
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"delete_{r['id']}")
        )
    text = "Ваши напоминания:\n" + "\n".join(lines)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[buttons_row])
    return text, keyboard


@router.message(CommandStart())
async def cmd_start(message: Message):
    logger.info("Пользователь %s запустил /start", message.chat.id)
    await message.answer(
        "Привет! Я бот-напоминалка.\n\n"
        "Напиши:\n"
        "/remind завтра в 9:00 оплатить счета\n"
        "/remind через 2 часа позвонить маме\n"
        "/remind каждый день в 21:00 выпить таблетки\n\n"
        "/list — мои напоминания (с кнопками удаления)\n"
        "/set_timezone Europe/Berlin — сменить часовой пояс"
    )


@router.message(Command("remind"))
async def cmd_remind(message: Message):
    try:
        user_tz = get_user_tz(message.chat.id)
        args = message.text.removeprefix("/remind").strip()
        result = parse_reminder(args, tz_name=user_tz)

        if result is None:
            await message.answer(
                "Не понял время 🤔\n"
                "Примеры:\n"
                "/remind завтра в 9:00 купить молоко\n"
                "/remind каждый день в 21:00 выпить таблетки"
            )
            return

        when, task, repeat = result
        add_reminder(message.chat.id, task, when, repeat)
        logger.info("Новое напоминание chat=%s когда=%s повтор=%s", message.chat.id, when, repeat)

        if repeat:
            label = REPEAT_LABELS.get(repeat, repeat)
            await message.answer(
                f"Запомнил! Начиная с {fmt(when, user_tz)} буду напоминать "
                f"{label}: «{task}»"
            )
        else:
            await message.answer(f"Запомнил! {fmt(when, user_tz)} напомню: «{task}»")
    except Exception:
        logger.exception("Ошибка в обработчике /remind")
        await message.answer("Что-то сломалось у меня внутри 😢 Попробуйте ещё раз позже.")


@router.message(Command("list"))
async def cmd_list(message: Message):
    try:
        user_tz = get_user_tz(message.chat.id)
        my = get_active_reminders(chat_id=message.chat.id)
        if not my:
            await message.answer("Активных напоминаний нет.")
            return
        text, keyboard = build_list(user_tz, my)
        await message.answer(text, reply_markup=keyboard)
    except Exception:
        logger.exception("Ошибка в обработчике /list")
        await message.answer("Что-то сломалось 😢 Попробуйте ещё раз позже.")


@router.message(Command("set_timezone"))
async def cmd_set_timezone(message: Message):
    args = message.text.removeprefix("/set_timezone").strip()
    if not args:
        await message.answer(
            "Укажите пояс, например:\n"
            "/set_timezone Europe/Moscow\n"
            "/set_timezone Europe/Berlin"
        )
        return
    try:
        pytz.timezone(args)
    except Exception:
        await message.answer(
            f"Не знаю такой пояс: «{args}» 🤔\n"
            "Пример: /set_timezone Europe/Berlin"
        )
        return

    set_user_tz(message.chat.id, args)
    logger.info("Пользователь %s сменил пояс на %s", message.chat.id, args)
    await message.answer(f"Готово! Теперь считаю время по поясу {args}")


@router.callback_query(lambda c: c.data.startswith("delete_"))
async def process_delete_callback(callback_query: types.CallbackQuery):
    try:
        rem_id = int(callback_query.data.split("_")[1])
        delete_reminder_by_id(rem_id)
        logger.info("Удалено напоминание id=%s", rem_id)
        await callback_query.answer("Удалено ✅")

        user_tz = get_user_tz(callback_query.message.chat.id)
        my = get_active_reminders(chat_id=callback_query.message.chat.id)
        if not my:
            await callback_query.message.edit_text("Список пуст.")
            return
        text, keyboard = build_list(user_tz, my)
        await callback_query.message.edit_text(text, reply_markup=keyboard)
    except Exception:
        logger.exception("Ошибка при удалении напоминания")
        await callback_query.answer("Не получилось удалить 😢", show_alert=True)



