"""
Telegram Bot for Task Management and Habit Tracking
"""
import os
import logging
from datetime import datetime, time, timedelta
from dotenv import load_dotenv
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes
)

from database import Database
from scheduler import TaskScheduler

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize database
db = Database()

# Conversation states
TASK_TITLE, TASK_TIME, TASK_RECURRENCE = range(3)

# Get timezone from env
TIMEZONE = pytz.timezone(os.getenv('TIMEZONE', 'Europe/Moscow'))

# Global scheduler instance
task_scheduler = None


def get_current_time():
    """Get current time in configured timezone"""
    return datetime.now(TIMEZONE)


def format_time(time_obj):
    """Format time object to HH:MM string"""
    if time_obj:
        return time_obj.strftime('%H:%M')
    return 'Не указано'


def is_task_current(task_time, buffer_minutes=30):
    """Check if task is currently active (within buffer time)"""
    if not task_time:
        return False
    
    now = get_current_time()
    task_datetime = datetime.combine(now.date(), task_time)
    task_datetime = TIMEZONE.localize(task_datetime)
    
    time_diff = abs((task_datetime - now).total_seconds() / 60)
    return time_diff <= buffer_minutes


def get_task_status_emoji(task, is_current=False):
    """Get emoji for task status"""
    if task.is_completed:
        return "✅"
    elif is_current:
        return "🔔"
    else:
        return "⏰"


def get_recurrence_text(recurrence):
    """Get Russian text for recurrence type"""
    recurrence_map = {
        'once': 'Однократно',
        'daily': 'Каждый день',
        'weekly': 'Каждую неделю',
        'monthly': 'Каждый месяц'
    }
    return recurrence_map.get(recurrence, 'Не указано')


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    db_user = db.get_or_create_user(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name
    )
    
    welcome_message = f"""
👋 Привет, {user.first_name}!

Я твой личный AI-помощник для управления задачами и привычками.

🎯 Основные команды:
/tasks - Показать все задачи
/add_task - Добавить новую задачу
/plans - Управление планами
/help - Помощь

Давай начнем организовывать твои дела!
"""
    
    await update.message.reply_text(welcome_message)


async def show_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show all user tasks"""
    query = update.callback_query
    user_id = update.effective_user.id
    
    # Get user from database
    db_user = db.get_or_create_user(telegram_id=user_id)
    tasks = db.get_user_tasks(db_user.id, include_completed=False)
    
    if not tasks:
        message = "📝 У тебя пока нет активных задач.\n\nИспользуй /add_task чтобы добавить новую задачу."
        if query:
            await query.edit_message_text(message)
        else:
            await update.message.reply_text(message)
        return
    
    # Build task list with inline buttons
    message = "📋 <b>Твои задачи:</b>\n\n"
    keyboard = []
    
    for task in tasks:
        is_current = is_task_current(task.time)
        emoji = get_task_status_emoji(task, is_current)
        time_str = format_time(task.time)
        recurrence_str = get_recurrence_text(task.recurrence)
        
        task_text = f"{emoji} <b>{task.title}</b>"
        if is_current:
            task_text += " 🎯 <i>(СЕЙЧАС!)</i>"
        
        message += f"{task_text}\n"
        message += f"   ⏰ Время: {time_str}\n"
        message += f"   🔄 {recurrence_str}\n"
        if task.description:
            message += f"   📝 {task.description}\n"
        message += "\n"
        
        # Add button for this task
        button_text = f"{emoji} {task.title} ({time_str})"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f"toggle_{task.id}")])
    
    keyboard.append([InlineKeyboardButton("➕ Добавить задачу", callback_data="add_task")])
    keyboard.append([InlineKeyboardButton("🔄 Обновить", callback_data="refresh_tasks")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if query:
        await query.edit_message_text(message, parse_mode='HTML', reply_markup=reply_markup)
    else:
        await update.message.reply_text(message, parse_mode='HTML', reply_markup=reply_markup)


async def toggle_task_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Toggle task completion status"""
    query = update.callback_query
    await query.answer()
    
    task_id = int(query.data.split('_')[1])
    task = db.toggle_task_status(task_id)
    
    if task:
        status = "выполнена ✅" if task.is_completed else "не выполнена ⏰"
        await query.answer(f"Задача '{task.title}' отмечена как {status}")
    
    # Refresh task list
    await show_tasks(update, context)


async def refresh_tasks_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Refresh task list"""
    query = update.callback_query
    await query.answer("Обновляю список задач...")
    await show_tasks(update, context)


async def start_add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start conversation to add a new task"""
    query = update.callback_query
    
    message = "➕ <b>Создание новой задачи</b>\n\nВведи название задачи:"
    
    if query:
        await query.answer()
        await query.edit_message_text(message, parse_mode='HTML')
    else:
        await update.message.reply_text(message, parse_mode='HTML')
    
    return TASK_TITLE


async def receive_task_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive task title"""
    context.user_data['task_title'] = update.message.text
    
    message = f"✏️ Задача: <b>{update.message.text}</b>\n\n"
    message += "⏰ Теперь укажи время выполнения в формате ЧЧ:ММ\n"
    message += "Например: 04:20 или 17:00\n\n"
    message += "Или отправь /skip чтобы пропустить"
    
    await update.message.reply_text(message, parse_mode='HTML')
    return TASK_TIME


async def receive_task_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive task time"""
    if update.message.text != '/skip':
        try:
            time_parts = update.message.text.split(':')
            hour = int(time_parts[0])
            minute = int(time_parts[1])
            context.user_data['task_time'] = time(hour=hour, minute=minute)
        except (ValueError, IndexError):
            await update.message.reply_text(
                "❌ Неверный формат времени. Попробуй еще раз (например: 04:20)"
            )
            return TASK_TIME
    else:
        context.user_data['task_time'] = None
    
    # Show recurrence options
    keyboard = [
        [InlineKeyboardButton("🔄 Каждый день", callback_data="recur_daily")],
        [InlineKeyboardButton("📅 Каждую неделю", callback_data="recur_weekly")],
        [InlineKeyboardButton("📆 Каждый месяц", callback_data="recur_monthly")],
        [InlineKeyboardButton("1️⃣ Один раз", callback_data="recur_once")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🔄 Как часто повторять эту задачу?",
        reply_markup=reply_markup
    )
    
    return TASK_RECURRENCE


async def receive_task_recurrence(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive task recurrence and save task"""
    query = update.callback_query
    await query.answer()
    
    recurrence_map = {
        'recur_daily': 'daily',
        'recur_weekly': 'weekly',
        'recur_monthly': 'monthly',
        'recur_once': 'once'
    }
    
    recurrence = recurrence_map.get(query.data, 'once')
    
    # Get user
    user_id = update.effective_user.id
    db_user = db.get_or_create_user(telegram_id=user_id)
    
    # Create task
    task = db.add_task(
        user_id=db_user.id,
        title=context.user_data['task_title'],
        time=context.user_data.get('task_time'),
        recurrence=recurrence
    )
    
    time_str = format_time(task.time)
    recurrence_str = get_recurrence_text(recurrence)
    
    message = f"✅ Задача создана!\n\n"
    message += f"📝 <b>{task.title}</b>\n"
    message += f"⏰ Время: {time_str}\n"
    message += f"🔄 {recurrence_str}"
    
    await query.edit_message_text(message, parse_mode='HTML')
    
    # Clear user data
    context.user_data.clear()
    
    return ConversationHandler.END


async def cancel_add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel task creation"""
    await update.message.reply_text("❌ Создание задачи отменено.")
    context.user_data.clear()
    return ConversationHandler.END


async def show_plans_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show plans management menu"""
    keyboard = [
        [InlineKeyboardButton("➕ Создать план", callback_data="add_task")],
        [InlineKeyboardButton("📋 Все планы", callback_data="refresh_tasks")],
        [InlineKeyboardButton("✅ Показать выполненные", callback_data="show_completed")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    message = "📅 <b>Управление планами</b>\n\n"
    message += "Выбери действие:"
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            message, parse_mode='HTML', reply_markup=reply_markup
        )
    else:
        await update.message.reply_text(
            message, parse_mode='HTML', reply_markup=reply_markup
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show help message"""
    help_text = """
📚 <b>Справка по командам</b>

🎯 <b>Основные команды:</b>
/start - Начать работу с ботом
/tasks - Показать список задач
/add_task - Добавить новую задачу
/plans - Меню управления планами
/help - Показать эту справку

📋 <b>Как использовать:</b>

1️⃣ Добавь задачу с помощью /add_task
2️⃣ Укажи название, время и частоту повторения
3️⃣ Просматривай задачи через /tasks
4️⃣ Нажимай на кнопки задач, чтобы отметить их выполненными

💡 <b>Особенности:</b>
• Текущие задачи подсвечиваются 🔔
• Выполненные задачи помечаются ✅
• Ежедневные задачи автоматически сбрасываются

Удачи в достижении целей! 💪
"""
    await update.message.reply_text(help_text, parse_mode='HTML')


async def check_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Check and send reminders for tasks"""
    # This function will be called by job queue
    # Implementation for sending reminders at specific times
    pass


def main():
    """Start the bot"""
    global task_scheduler
    
    # Get bot token from environment
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN not found in environment variables")
    
    # Create application
    application = Application.builder().token(token).build()
    
    # Initialize and start scheduler
    bot = application.bot
    task_scheduler = TaskScheduler(bot, db, TIMEZONE)
    task_scheduler.start()
    
    # Add conversation handler for adding tasks
    add_task_conv = ConversationHandler(
        entry_points=[
            CommandHandler('add_task', start_add_task),
            CallbackQueryHandler(start_add_task, pattern='^add_task$')
        ],
        states={
            TASK_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_task_title)],
            TASK_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_task_time)],
            TASK_RECURRENCE: [CallbackQueryHandler(receive_task_recurrence, pattern='^recur_')]
        },
        fallbacks=[CommandHandler('cancel', cancel_add_task)]
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("tasks", show_tasks))
    application.add_handler(CommandHandler("plans", show_plans_menu))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(add_task_conv)
    
    # Callback query handlers
    application.add_handler(CallbackQueryHandler(toggle_task_callback, pattern='^toggle_'))
    application.add_handler(CallbackQueryHandler(refresh_tasks_callback, pattern='^refresh_tasks$'))
    
    # Start the bot
    logger.info("Starting bot...")
    try:
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    finally:
        # Stop scheduler on shutdown
        if task_scheduler:
            task_scheduler.stop()


if __name__ == '__main__':
    main()
