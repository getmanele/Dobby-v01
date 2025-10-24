import os
from dotenv import load_dotenv

load_dotenv()

# Bot configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Database configuration
DATABASE_PATH = 'habits_bot.db'

# Timezone configuration
TIMEZONE = 'Europe/Moscow'  # Adjust to your timezone

# Bot messages
MESSAGES = {
    'welcome': '🤖 Добро пожаловать в ваш персональный ИИ-помощник!\n\nЯ помогу вам отслеживать привычки, планы и напоминания.',
    'main_menu': '📋 Главное меню',
    'tasks_today': '📅 Задачи на сегодня',
    'create_plan': '➕ Создать план',
    'settings': '⚙️ Настройки',
    'task_completed': '✅ Задача выполнена!',
    'task_pending': '⏳ Задача в ожидании',
}

# Button texts
BUTTONS = {
    'tasks_today': '📅 Задачи на сегодня',
    'create_plan': '➕ Создать план',
    'settings': '⚙️ Настройки',
    'back': '🔙 Назад',
    'done': '✅ Выполнено',
    'pending': '⏳ В ожидании',
    'daily': '📅 Каждый день',
    'weekly': '📅 Каждую неделю', 
    'monthly': '📅 Каждый месяц',
    'once': '🔂 Один раз',
}