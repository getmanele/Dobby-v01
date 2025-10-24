from __future__ import annotations
import asyncio
import os
from datetime import datetime, date, time
from zoneinfo import ZoneInfo
from typing import Dict, Tuple, Optional, List, Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from .db import Database
from .models import Recurrence
from .scheduler import schedule_plan

# Conversation states
(ASK_TITLE, ASK_TIME, ASK_RECURRENCE, ASK_WEEKDAY, ASK_MONTHDAY) = range(5)

WEEKDAYS_RU = [
    "Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"
]

RECURRENCE_LABELS = {
    Recurrence.daily.value: "Каждый день",
    Recurrence.weekly.value: "Раз в неделю",
    Recurrence.monthly.value: "Раз в месяц",
}


def get_user_tz() -> ZoneInfo:
    tz = os.getenv("TZ", "Europe/Warsaw")
    try:
        return ZoneInfo(tz)
    except Exception:
        return ZoneInfo("UTC")


def h_m_str(h: int, m: int) -> str:
    return f"{h:02d}:{m:02d}"


class BotApp:
    def __init__(self, token: str, db_path: str = "bot.db") -> None:
        self.db = Database(db_path)
        self.application: Application = ApplicationBuilder().token(token).build()
        self._register_handlers()

    def _register_handlers(self) -> None:
        self.application.add_handler(CommandHandler("start", self.cmd_start))
        self.application.add_handler(CommandHandler("menu", self.cmd_menu))
        self.application.add_handler(CommandHandler("plans", self.cmd_plans))
        # Text menu shortcuts in Russian
        self.application.add_handler(MessageHandler(filters.Regex(r"^Создать план(ы)?$"), self.create_entry))
        self.application.add_handler(MessageHandler(filters.Regex(r"^Задачи сегодня$"), self.cmd_plans))

        create_conv = ConversationHandler(
            entry_points=[CommandHandler("create", self.create_entry)],
            states={
                ASK_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.create_title)],
                ASK_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.create_time)],
                ASK_RECURRENCE: [CallbackQueryHandler(self.create_recurrence_choice)],
                ASK_WEEKDAY: [CallbackQueryHandler(self.create_weekday_choice)],
                ASK_MONTHDAY: [CallbackQueryHandler(self.create_monthday_choice)],
            },
            fallbacks=[CommandHandler("cancel", self.create_cancel)],
        )
        self.application.add_handler(create_conv)

        self.application.add_handler(CallbackQueryHandler(self.on_toggle, pattern=r"^toggle:"))

    async def start(self) -> None:
        await self.db.init()
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        # Load existing plans and schedule reminders
        await self._schedule_all_plans()

    async def stop(self) -> None:
        await self.application.updater.stop()
        await self.application.stop()
        await self.application.shutdown()

    async def _schedule_all_plans(self) -> None:
        rows = await self.db.list_all_plans_with_users()
        for pid, chat_id, title, hour, minute, recurrence, day_of_week, day_of_month, tz_name in rows:
            try:
                tz = ZoneInfo(tz_name)
            except Exception:
                tz = ZoneInfo("UTC")
            await schedule_plan(
                self.application,
                self.db,
                pid,
                int(chat_id),
                title,
                int(hour),
                int(minute),
                recurrence,
                day_of_week,
                day_of_month,
                tz,
            )

    # Commands
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        await self.db.get_or_create_user(chat_id)
        kb = ReplyKeyboardMarkup(
            [[KeyboardButton("Задачи сегодня"), KeyboardButton("Создать план")]],
            resize_keyboard=True,
        )
        await update.message.reply_text(
            "Привет! Я помогу с планами и напоминаниями.\n\n" \
            "Команды:\n" \
            "/plans — показать задачи на сегодня\n" \
            "/create — создать план\n" \
            "/cancel — отменить создание",
            reply_markup=kb,
        )

    async def cmd_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        kb = ReplyKeyboardMarkup(
            [[KeyboardButton("Задачи сегодня"), KeyboardButton("Создать план")]],
            resize_keyboard=True,
        )
        await update.message.reply_text("Меню:", reply_markup=kb)

    async def cmd_plans(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        user_id = await self.db.get_or_create_user(chat_id)
        today = datetime.now(tz=get_user_tz()).date()
        plans = await self.db.list_plans_for_today(user_id, today)
        if not plans:
            await update.message.reply_text("На сегодня планов нет. Используй /create чтобы добавить.")
            return
        await self._send_plans(update, plans, today)

    def _build_plans_keyboard(self, plans: List[Tuple[Any, ...]], now: datetime) -> InlineKeyboardMarkup:
        tz = get_user_tz()
        buttons: List[List[InlineKeyboardButton]] = []
        for pid, title, hour, minute, recurrence, status in plans:
            current = now.hour == hour and 0 <= now.minute - minute < 60
            check = "✅" if status == 1 else "⬜️"
            time_part = h_m_str(hour, minute)
            label = f"{check} {time_part} • {title}"
            if current:
                label = "🟢 " + label
            buttons.append([InlineKeyboardButton(label, callback_data=f"toggle:{pid}")])
        return InlineKeyboardMarkup(buttons)

    async def _send_plans(self, update: Update, plans, for_date: date) -> None:
        now = datetime.now(tz=get_user_tz())
        kb = self._build_plans_keyboard(plans, now)
        await update.message.reply_text("Задачи на сегодня:", reply_markup=kb)

    # Toggle completion
    async def on_toggle(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        await query.answer()
        pid = int(query.data.split(":", 1)[1])
        today = datetime.now(tz=get_user_tz()).date()
        new_status = await self.db.toggle_completion(pid, today)
        # Refresh the list
        chat_id = query.message.chat_id
        user_id = await self.db.get_or_create_user(chat_id)
        plans = await self.db.list_plans_for_today(user_id, today)
        now = datetime.now(tz=get_user_tz())
        kb = self._build_plans_keyboard(plans, now)
        await query.edit_message_text("Задачи на сегодня:", reply_markup=kb)

    # Create plan flow
    async def create_entry(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        await update.message.reply_text("Введи название задачи (например: Почистить зубы)")
        return ASK_TITLE

    async def create_title(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        context.user_data["new_title"] = update.message.text.strip()
        await update.message.reply_text("Введи время в формате ЧЧ:ММ (например: 04:20)")
        return ASK_TIME

    async def create_time(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        txt = update.message.text.strip()
        try:
            h, m = txt.split(":")
            h, m = int(h), int(m)
            if not (0 <= h <= 23 and 0 <= m <= 59):
                raise ValueError
        except Exception:
            await update.message.reply_text("Неверный формат. Введи время как ЧЧ:ММ, например 04:20")
            return ASK_TIME
        context.user_data["new_hour"] = h
        context.user_data["new_minute"] = m
        buttons = [
            [InlineKeyboardButton(RECURRENCE_LABELS[Recurrence.daily.value], callback_data=f"rec:{Recurrence.daily.value}")],
            [InlineKeyboardButton(RECURRENCE_LABELS[Recurrence.weekly.value], callback_data=f"rec:{Recurrence.weekly.value}")],
            [InlineKeyboardButton(RECURRENCE_LABELS[Recurrence.monthly.value], callback_data=f"rec:{Recurrence.monthly.value}")],
        ]
        await update.message.reply_text(
            "Повторение?", reply_markup=InlineKeyboardMarkup(buttons)
        )
        return ASK_RECURRENCE

    async def create_recurrence_choice(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()
        rec = query.data.split(":", 1)[1]
        context.user_data["new_recurrence"] = rec
        if rec == Recurrence.daily.value:
            return await self._finalize_create(query, context)
        elif rec == Recurrence.weekly.value:
            buttons = [
                [InlineKeyboardButton(name, callback_data=f"wd:{idx}") for idx, name in enumerate(WEEKDAYS_RU)]
            ]
            await query.edit_message_text("Выбери день недели", reply_markup=InlineKeyboardMarkup(buttons))
            return ASK_WEEKDAY
        else:
            # monthly
            rows = []
            row = []
            for d in range(1, 32):
                row.append(InlineKeyboardButton(str(d), callback_data=f"md:{d}"))
                if len(row) == 7:
                    rows.append(row)
                    row = []
            if row:
                rows.append(row)
            await query.edit_message_text("Выбери день месяца", reply_markup=InlineKeyboardMarkup(rows))
            return ASK_MONTHDAY

    async def create_weekday_choice(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()
        wd = int(query.data.split(":", 1)[1])
        context.user_data["new_weekday"] = wd
        return await self._finalize_create(query, context)

    async def create_monthday_choice(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query
        await query.answer()
        md = int(query.data.split(":", 1)[1])
        context.user_data["new_monthday"] = md
        return await self._finalize_create(query, context)

    async def _finalize_create(self, query, context: ContextTypes.DEFAULT_TYPE) -> int:
        chat_id = query.message.chat_id
        user_id = await self.db.get_or_create_user(chat_id)
        title = context.user_data.get("new_title")
        hour = context.user_data.get("new_hour")
        minute = context.user_data.get("new_minute")
        recurrence = context.user_data.get("new_recurrence")
        day_of_week = context.user_data.get("new_weekday")
        day_of_month = context.user_data.get("new_monthday")
        pid = await self.db.add_plan(user_id, title, hour, minute, recurrence, day_of_week, day_of_month)
        await query.edit_message_text(
            f"План создан: {h_m_str(hour, minute)} • {title} • {RECURRENCE_LABELS[recurrence]}"
        )
        # Schedule reminder for the new plan
        # Fetch user's timezone from DB
        chat_id_num, tz_name = await self.db.get_user_by_id(user_id)
        tz = ZoneInfo(tz_name)
        await schedule_plan(
            self.application,
            self.db,
            pid,
            chat_id_num,
            title,
            hour,
            minute,
            recurrence,
            day_of_week,
            day_of_month,
            tz,
        )
        return ConversationHandler.END

    async def create_cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        await update.message.reply_text("Создание отменено")
        return ConversationHandler.END


async def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN not set. Put it into .env or environment.")
    app = BotApp(token)
    try:
        await app.start()
        # Run forever
        await asyncio.Event().wait()
    finally:
        await app.stop()

    
    
    
    


if __name__ == "__main__":
    asyncio.run(main())
