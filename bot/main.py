import os
import re
from datetime import datetime, date, time, timedelta
from typing import Optional, Tuple, List

from dotenv import load_dotenv
from tzlocal import get_localzone
from zoneinfo import ZoneInfo

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from telegram.constants import ParseMode
from telegram.ext import (
    ApplicationBuilder,
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
)

from .db import Database, Plan

# Conversation states
TITLE, TIME_SEL, RECUR, WEEKDAY, MONTHDAY, ONCE_DATE = range(6)


def get_tz() -> ZoneInfo:
    load_dotenv()
    tz_name = os.getenv("TIMEZONE")
    if tz_name:
        try:
            return ZoneInfo(tz_name)
        except Exception:
            pass
    try:
        return get_localzone()  # type: ignore[return-value]
    except Exception:
        return ZoneInfo("UTC")


TZ = get_tz()
DB = Database(path=os.path.join(os.path.dirname(__file__), "data.sqlite3"))


def parse_hhmm(text: str) -> Optional[Tuple[int, int]]:
    m = re.fullmatch(r"\s*([01]?\d|2[0-3]):([0-5]\d)\s*", text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def parse_yyyy_mm_dd(text: str) -> Optional[date]:
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except Exception:
        return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat:
        return
    kb = ReplyKeyboardMarkup(
        [[KeyboardButton("Сегодня"), KeyboardButton("Создать планы")]],
        resize_keyboard=True,
    )
    await context.bot.send_message(
        chat_id=chat.id,
        text=(
            "Привет! Я помогу с распорядком и напоминаниями.\n\n"
            "- Нажми ‘Сегодня’ чтобы увидеть задачи на сегодня.\n"
            "- Нажми ‘Создать планы’ чтобы добавить повторяющиеся задачи."
        ),
        reply_markup=kb,
    )


def _build_today_keyboard(items: List[Tuple[Plan, bool]]) -> InlineKeyboardMarkup:
    now = datetime.now(TZ)
    rows: List[List[InlineKeyboardButton]] = []
    # Determine current by time: first upcoming not-done; else last
    current_index = None
    upcoming_indices = [i for i, (p, done) in enumerate(items) if not done and _time_to_dt(p.time_hhmm) >= now]
    if upcoming_indices:
        current_index = upcoming_indices[0]
    elif items:
        current_index = len(items) - 1

    for idx, (p, done) in enumerate(items):
        prefix = "▶️ " if idx == current_index else ("✅ " if done else "⬜️ ")
        text = f"{prefix}{p.time_hhmm} — {p.title}"
        cb = f"T:{p.id}:{date.today().isoformat()}"
        rows.append([InlineKeyboardButton(text=text, callback_data=cb)])
    return InlineKeyboardMarkup(rows)


def _time_to_dt(hhmm: str) -> datetime:
    hh, mm = map(int, hhmm.split(":"))
    today = date.today()
    return datetime(today.year, today.month, today.day, hh, mm, tzinfo=TZ)


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat:
        return
    items = DB.plans_for_date(chat.id, date.today())
    if not items:
        await update.effective_message.reply_text(
            "На сегодня планов нет. Нажми ‘Создать планы’."
        )
        return
    lines = []
    for p, done in items:
        status = "✅" if done else "⬜️"
        lines.append(f"{status} {p.time_hhmm} — {p.title}")
    text = "\n".join(lines)
    await update.effective_message.reply_text(
        text,
        reply_markup=_build_today_keyboard(items),
    )


async def toggle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    data = query.data or ""
    if not data.startswith("T:"):
        return
    try:
        _, plan_id_str, day_str = data.split(":", 2)
        plan_id = int(plan_id_str)
        day = datetime.strptime(day_str, "%Y-%m-%d").date()
    except Exception:
        return
    new_done = DB.toggle_completion(plan_id, day)
    plan = DB.get_plan(plan_id)
    if not plan:
        return
    # Edit message keyboard to reflect toggle
    chat_id = query.message.chat_id if query.message else None
    if chat_id:
        items = DB.plans_for_date(chat_id, day)
        await query.edit_message_reply_markup(reply_markup=_build_today_keyboard(items))
    await query.reply_text(
        f"{('✅' if new_done else '⬜️')} {plan.time_hhmm} — {plan.title}"
    )


# Conversation: create plan
async def create_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text("Введите название плана (например: Почистить зубы)")
    return TITLE


async def recv_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()
    if not text:
        await update.message.reply_text("Название не должно быть пустым. Введите ещё раз.")
        return TITLE
    context.user_data["title"] = text
    await update.message.reply_text(
        "Укажите время в формате ЧЧ:ММ (например: 04:20)"
    )
    return TIME_SEL


async def recv_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()
    parsed = parse_hhmm(text)
    if not parsed:
        await update.message.reply_text("Неверный формат. Введите время как ЧЧ:ММ, например 17:00")
        return TIME_SEL
    hh, mm = parsed
    context.user_data["time_hhmm"] = f"{hh:02d}:{mm:02d}"
    # Ask recurrence
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("Каждый день", callback_data="recur:daily")],
            [InlineKeyboardButton("Раз в неделю", callback_data="recur:weekly")],
            [InlineKeyboardButton("Раз в месяц", callback_data="recur:monthly")],
            [InlineKeyboardButton("Один раз", callback_data="recur:once")],
        ]
    )
    await update.message.reply_text("Как повторять?", reply_markup=kb)
    return RECUR


async def recv_recur(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return ConversationHandler.END
    await query.answer()
    data = query.data or ""
    if not data.startswith("recur:"):
        return RECUR
    recur = data.split(":", 1)[1]
    context.user_data["recurrence"] = recur
    if recur == "weekly":
        # Ask weekday
        wk = [
            ("Пн", 0), ("Вт", 1), ("Ср", 2), ("Чт", 3), ("Пт", 4), ("Сб", 5), ("Вс", 6)
        ]
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(text, callback_data=f"dow:{val}")] for text, val in wk]
        )
        await query.edit_message_text("Выберите день недели:", reply_markup=kb)
        return WEEKDAY
    elif recur == "monthly":
        await query.edit_message_text("Укажите день месяца (1-31):")
        return MONTHDAY
    elif recur == "once":
        await query.edit_message_text("Укажите дату в формате ГГГГ-ММ-ДД:")
        return ONCE_DATE
    else:
        # daily
        return await finalize_plan(query, context, dow=None, dom=None, once_date=None)


async def recv_weekday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return ConversationHandler.END
    await query.answer()
    data = query.data or ""
    if not data.startswith("dow:"):
        return WEEKDAY
    dow = int(data.split(":", 1)[1])
    return await finalize_plan(query, context, dow=dow, dom=None, once_date=None)


async def recv_monthday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()
    if not text.isdigit():
        await update.message.reply_text("Введите число 1-31")
        return MONTHDAY
    dom = int(text)
    if dom < 1 or dom > 31:
        await update.message.reply_text("Введите число 1-31")
        return MONTHDAY
    return await finalize_plan(update, context, dow=None, dom=dom, once_date=None)


async def recv_once_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()
    d = parse_yyyy_mm_dd(text)
    if not d:
        await update.message.reply_text("Формат даты: ГГГГ-ММ-ДД")
        return ONCE_DATE
    return await finalize_plan(update, context, dow=None, dom=None, once_date=d.isoformat())


async def finalize_plan(carrier_update_or_query, context: ContextTypes.DEFAULT_TYPE, *, dow: Optional[int], dom: Optional[int], once_date: Optional[str]):
    title = context.user_data.get("title")
    time_hhmm = context.user_data.get("time_hhmm")
    recurrence = context.user_data.get("recurrence", "daily")
    chat_id = (
        carrier_update_or_query.message.chat_id
        if getattr(carrier_update_or_query, "message", None)
        else carrier_update_or_query.message.chat_id
    )
    plan_id = DB.add_plan(
        chat_id=chat_id,
        title=str(title),
        time_hhmm=str(time_hhmm),
        recurrence=str(recurrence),
        dow=dow,
        dom=dom,
        once_date=once_date,
    )
    plan = DB.get_plan(plan_id)
    if plan:
        await schedule_plan(context.application, plan)
    text = (
        f"План создан: {time_hhmm} — {title}\n"
        f"Повторение: {recurrence_desc(recurrence, dow, dom, once_date)}"
    )
    # Send confirmation
    if getattr(carrier_update_or_query, "edit_message_text", None):
        await carrier_update_or_query.edit_message_text(text)
    else:
        await carrier_update_or_query.message.reply_text(text)
    return ConversationHandler.END


def recurrence_desc(recur: str, dow: Optional[int], dom: Optional[int], once_date: Optional[str]) -> str:
    if recur == "daily":
        return "каждый день"
    if recur == "weekly":
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        return f"каждую неделю ({days[dow]})" if dow is not None else "каждую неделю"
    if recur == "monthly":
        return f"каждый месяц (день {dom})" if dom else "каждый месяц"
    if recur == "once":
        return f"один раз ({once_date})" if once_date else "один раз"
    return recur


async def reminder_callback(context: ContextTypes.DEFAULT_TYPE) -> None:
    job = context.job
    if not job:
        return
    data = job.data or {}
    chat_id = data.get("chat_id")
    plan_id = data.get("plan_id")
    plan = DB.get_plan(plan_id)
    if not plan:
        return
    today = date.today()
    if not _occurs_today(plan, today):
        return
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("Отметить как сделано", callback_data=f"T:{plan.id}:{today.isoformat()}")]]
    )
    await context.bot.send_message(
        chat_id=chat_id,
        text=f"Напоминание: {plan.time_hhmm} — {plan.title}",
        reply_markup=kb,
    )
    # Reschedule for monthly or once
    if plan.recurrence == "monthly":
        await schedule_monthly(context.application, plan)
    if plan.recurrence == "once":
        # one-time: nothing else
        pass


def _occurs_today(plan: Plan, today: date) -> bool:
    from .db import Database
    dummy_db = Database(path=DB.path)
    return dummy_db._occurs_on(plan, today)  # reuse logic


async def schedule_plan(app: Application, plan: Plan) -> None:
    jq = app.job_queue
    hh, mm = map(int, plan.time_hhmm.split(":"))
    at_time = time(hour=hh, minute=mm, tzinfo=TZ)
    if plan.recurrence == "daily":
        jq.run_daily(reminder_callback, time=at_time, data={"chat_id": plan.chat_id, "plan_id": plan.id}, name=f"plan_daily_{plan.id}")
    elif plan.recurrence == "weekly":
        jq.run_daily(
            reminder_callback,
            time=at_time,
            days=(plan.dow,),
            data={"chat_id": plan.chat_id, "plan_id": plan.id},
            name=f"plan_weekly_{plan.id}",
        )
    elif plan.recurrence == "monthly":
        await schedule_monthly(app, plan)
    elif plan.recurrence == "once":
        if plan.once_date:
            d = datetime.strptime(plan.once_date, "%Y-%m-%d").date()
            dt = datetime(d.year, d.month, d.day, hh, mm, tzinfo=TZ)
            delay = max((dt - datetime.now(TZ)).total_seconds(), 0)
            jq.run_once(
                reminder_callback,
                when=delay,
                data={"chat_id": plan.chat_id, "plan_id": plan.id},
                name=f"plan_once_{plan.id}",
            )


async def schedule_monthly(app: Application, plan: Plan) -> None:
    jq = app.job_queue
    hh, mm = map(int, plan.time_hhmm.split(":"))
    # next run date: next month day 'dom', or if dom exceeds month, last day
    now = datetime.now(TZ)
    dom = plan.dom or 1
    year, month = now.year, now.month
    # Compute next occurrence >= now
    for _ in range(2):  # current month or next month
        from calendar import monthrange
        last = monthrange(year, month)[1]
        day = dom if dom <= last else last
        candidate = datetime(year, month, day, hh, mm, tzinfo=TZ)
        if candidate > now:
            delay = (candidate - now).total_seconds()
            jq.run_once(
                reminder_callback,
                when=delay,
                data={"chat_id": plan.chat_id, "plan_id": plan.id},
                name=f"plan_monthly_{plan.id}",
            )
            return
        # move to next month
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1


async def schedule_all(app: Application) -> None:
    plans = DB.get_all_plans()
    for p in plans:
        await schedule_plan(app, p)


def build_application() -> Application:
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set. Put it in .env")
    app = ApplicationBuilder().token(token).build()

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("today", today))
    # Text buttons
    app.add_handler(MessageHandler(filters.Regex(r"^Сегодня$"), today))
    # Toggle callback
    app.add_handler(CallbackQueryHandler(toggle_callback, pattern=r"^T:"))

    # Conversation for creating plans
    conv = ConversationHandler(
        entry_points=[
            CommandHandler("create", create_entry),
            MessageHandler(filters.Regex(r"^Создать планы$"), create_entry),
        ],
        states={
            TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, recv_title)],
            TIME_SEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, recv_time)],
            RECUR: [CallbackQueryHandler(recv_recur, pattern=r"^recur:")],
            WEEKDAY: [CallbackQueryHandler(recv_weekday, pattern=r"^dow:")],
            MONTHDAY: [MessageHandler(filters.TEXT & ~filters.COMMAND, recv_monthday)],
            ONCE_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, recv_once_date)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)],
        allow_reentry=True,
    )
    app.add_handler(conv)

    # On startup: schedule all jobs
    app.post_init = schedule_all  # type: ignore[assignment]
    return app


def main() -> None:
    app = build_application()
    app.run_polling(close_loop=False)


if __name__ == "__main__":
    main()
