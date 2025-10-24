from __future__ import annotations
from datetime import datetime, timedelta, time, date
from zoneinfo import ZoneInfo
from typing import Optional, Tuple

from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CallbackContext

from .db import Database


def local_now(tz: ZoneInfo) -> datetime:
    return datetime.now(tz=tz)


def next_run_for_daily(target: time, now: datetime) -> datetime:
    run = now.replace(hour=target.hour, minute=target.minute, second=0, microsecond=0)
    if run <= now:
        run += timedelta(days=1)
    return run


def next_run_for_weekly(target: time, weekday: int, now: datetime) -> datetime:
    days_ahead = (weekday - now.weekday()) % 7
    run = now.replace(hour=target.hour, minute=target.minute, second=0, microsecond=0) + timedelta(days=days_ahead)
    if run <= now:
        run += timedelta(days=7)
    return run


def next_run_for_monthly(target: time, dom: int, now: datetime) -> datetime:
    # naive: schedule for this month if day exists else next month
    year, month = now.year, now.month
    try:
        run = now.replace(day=dom, hour=target.hour, minute=target.minute, second=0, microsecond=0)
        if run <= now:
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1
            run = run.replace(year=year, month=month, day=dom)
        return run
    except ValueError:
        # if day doesn't exist (e.g., 31 in Feb), push to next month until valid
        for _ in range(12):
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1
            try:
                return run.replace(year=year, month=month, day=dom)
            except ValueError:
                continue
        # fallback one day later
        return now + timedelta(days=30)


async def schedule_plan(app: Application, db: Database, plan_id: int, chat_id: int, title: str, hour: int, minute: int, recurrence: str, day_of_week: Optional[int], day_of_month: Optional[int], tz: ZoneInfo) -> None:
    target = time(hour, minute)
    now = local_now(tz)

    if recurrence == "daily":
        first_run = next_run_for_daily(target, now)
        interval = 24 * 60 * 60

        async def daily_job(context: CallbackContext) -> None:
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("Отметить", callback_data=f"toggle:{plan_id}")]])
            await context.bot.send_message(chat_id, f"Напоминание: {title}", reply_markup=kb)

        app.job_queue.run_repeating(daily_job, interval=interval, first=first_run)
    elif recurrence == "weekly" and day_of_week is not None:
        first_run = next_run_for_weekly(target, day_of_week, now)
        interval = 7 * 24 * 60 * 60

        async def weekly_job(context: CallbackContext) -> None:
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("Отметить", callback_data=f"toggle:{plan_id}")]])
            await context.bot.send_message(chat_id, f"Напоминание: {title}", reply_markup=kb)

        app.job_queue.run_repeating(weekly_job, interval=interval, first=first_run)
    elif recurrence == "monthly" and day_of_month is not None:
        async def monthly_job(context: CallbackContext) -> None:
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("Отметить", callback_data=f"toggle:{plan_id}")]])
            await context.bot.send_message(chat_id, f"Напоминание: {title}", reply_markup=kb)
            # schedule the next monthly run
            nxt = next_run_for_monthly(target, day_of_month, local_now(tz))
            context.job_queue.run_once(monthly_job, when=nxt)

        first_run = next_run_for_monthly(target, day_of_month, now)
        app.job_queue.run_once(monthly_job, when=first_run)
