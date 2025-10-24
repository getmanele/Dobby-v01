import os
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database import TaskDatabase
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TaskBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.db = TaskDatabase()
        self.scheduler = AsyncIOScheduler()
        self.app = None
        
        # Эмодзи для интерфейса
        self.emojis = {
            'pending': '⏳',
            'completed': '✅',
            'in_progress': '🔄',
            'time': '⏰',
            'add': '➕',
            'list': '📋',
            'settings': '⚙️',
            'delete': '🗑️',
            'edit': '✏️'
        }
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        user = update.effective_user
        self.db.add_user(user.id, user.username)
        
        welcome_text = f"""
Привет, {user.first_name}! 👋

Я твой персональный ИИ-помощник для управления делами и привычками!

🔹 Могу напоминать о задачах по времени
🔹 Отслеживаю твои привычки и планы  
🔹 Помогаю организовать распорядок дня
🔹 Веду статистику выполнения

Используй меню ниже для управления:
        """
        
        keyboard = self.get_main_menu()
        await update.message.reply_text(welcome_text, reply_markup=keyboard)
    
    def get_main_menu(self) -> InlineKeyboardMarkup:
        """Главное меню"""
        keyboard = [
            [
                InlineKeyboardButton(f"{self.emojis['list']} Мои задачи", callback_data="show_tasks"),
                InlineKeyboardButton(f"{self.emojis['add']} Создать план", callback_data="create_task")
            ],
            [
                InlineKeyboardButton(f"{self.emojis['time']} Текущие дела", callback_data="current_tasks"),
                InlineKeyboardButton(f"{self.emojis['settings']} Настройки", callback_data="settings")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    async def show_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать все задачи пользователя"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        tasks = self.db.get_user_tasks(user_id)
        
        if not tasks:
            text = "У вас пока нет задач. Создайте первую!"
            keyboard = [[InlineKeyboardButton(f"{self.emojis['add']} Создать задачу", callback_data="create_task")]]
        else:
            text = "📋 Ваши задачи:\n\n"
            keyboard = []
            
            # Группируем задачи по статусу
            pending_tasks = [t for t in tasks if t['status'] == 'pending']
            completed_tasks = [t for t in tasks if t['status'] == 'completed']
            
            if pending_tasks:
                text += "⏳ Активные задачи:\n"
                for task in pending_tasks:
                    status_emoji = self.get_task_emoji(task)
                    time_str = f" ({task['scheduled_time']})" if task['scheduled_time'] else ""
                    text += f"{status_emoji} {task['title']}{time_str}\n"
                    
                    # Добавляем кнопку для каждой задачи
                    keyboard.append([
                        InlineKeyboardButton(
                            f"{status_emoji} {task['title'][:30]}...", 
                            callback_data=f"task_{task['id']}"
                        )
                    ])
                text += "\n"
            
            if completed_tasks:
                text += "✅ Выполненные задачи:\n"
                for task in completed_tasks[-5:]:  # Показываем последние 5
                    text += f"✅ {task['title']}\n"
                text += "\n"
        
        # Добавляем кнопки управления
        keyboard.extend([
            [InlineKeyboardButton(f"{self.emojis['add']} Новая задача", callback_data="create_task")],
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ])
        
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    
    def get_task_emoji(self, task: Dict) -> str:
        """Получить эмодзи для задачи в зависимости от времени и статуса"""
        if task['status'] == 'completed':
            return '✅'
        
        if task['scheduled_time']:
            current_time = datetime.now().strftime('%H:%M')
            if task['scheduled_time'] == current_time:
                return '🔥'  # Текущая задача
            elif task['scheduled_time'] < current_time:
                return '🔴'  # Просроченная
        
        return '⏳'  # Обычная задача
    
    async def task_detail(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать детали задачи"""
        query = update.callback_query
        await query.answer()
        
        task_id = int(query.data.split('_')[1])
        user_id = query.from_user.id
        
        # Получаем задачу из базы
        tasks = self.db.get_user_tasks(user_id)
        task = next((t for t in tasks if t['id'] == task_id), None)
        
        if not task:
            await query.edit_message_text("Задача не найдена.")
            return
        
        # Формируем текст с деталями
        status_emoji = self.emojis.get(task['status'], '❓')
        text = f"{status_emoji} **{task['title']}**\n\n"
        
        if task['description']:
            text += f"📝 Описание: {task['description']}\n"
        
        if task['scheduled_time']:
            text += f"⏰ Время: {task['scheduled_time']}\n"
        
        text += f"🔄 Повтор: {self.get_repeat_text(task['repeat_type'])}\n"
        text += f"📊 Статус: {self.get_status_text(task['status'])}\n"
        
        # Кнопки управления задачей
        keyboard = []
        
        if task['status'] == 'pending':
            keyboard.append([InlineKeyboardButton("✅ Выполнено", callback_data=f"complete_{task_id}")])
        else:
            keyboard.append([InlineKeyboardButton("⏳ Вернуть в работу", callback_data=f"reopen_{task_id}")])
        
        keyboard.extend([
            [
                InlineKeyboardButton(f"{self.emojis['edit']} Изменить", callback_data=f"edit_{task_id}"),
                InlineKeyboardButton(f"{self.emojis['delete']} Удалить", callback_data=f"delete_{task_id}")
            ],
            [InlineKeyboardButton("🔙 К списку задач", callback_data="show_tasks")]
        ])
        
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    def get_repeat_text(self, repeat_type: str) -> str:
        """Получить текстовое описание типа повтора"""
        repeat_map = {
            'once': 'Однократно',
            'daily': 'Каждый день',
            'weekly': 'Раз в неделю',
            'monthly': 'Раз в месяц'
        }
        return repeat_map.get(repeat_type, 'Неизвестно')
    
    def get_status_text(self, status: str) -> str:
        """Получить текстовое описание статуса"""
        status_map = {
            'pending': 'Ожидает выполнения',
            'completed': 'Выполнено',
            'in_progress': 'В процессе'
        }
        return status_map.get(status, 'Неизвестно')
    
    async def complete_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Отметить задачу как выполненную"""
        query = update.callback_query
        await query.answer("Задача отмечена как выполненная! ✅")
        
        task_id = int(query.data.split('_')[1])
        user_id = query.from_user.id
        
        self.db.update_task_status(task_id, user_id, 'completed')
        
        # Возвращаемся к деталям задачи
        context.user_data['callback_data'] = f"task_{task_id}"
        await self.task_detail(update, context)
    
    async def reopen_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Вернуть задачу в работу"""
        query = update.callback_query
        await query.answer("Задача возвращена в работу! ⏳")
        
        task_id = int(query.data.split('_')[1])
        user_id = query.from_user.id
        
        self.db.update_task_status(task_id, user_id, 'pending')
        
        # Возвращаемся к деталям задачи
        context.user_data['callback_data'] = f"task_{task_id}"
        await self.task_detail(update, context)
    
    async def create_task_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Меню создания новой задачи"""
        query = update.callback_query
        await query.answer()
        
        text = """
📝 **Создание нового плана**

Выберите тип задачи:
        """
        
        keyboard = [
            [InlineKeyboardButton("⏰ С определенным временем", callback_data="create_timed")],
            [InlineKeyboardButton("📅 Повторяющаяся задача", callback_data="create_recurring")],
            [InlineKeyboardButton("📝 Простая задача", callback_data="create_simple")],
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    async def current_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать текущие задачи на сегодня"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        current_time = datetime.now().strftime('%H:%M')
        
        # Получаем все активные задачи
        tasks = self.db.get_user_tasks(user_id, 'pending')
        
        # Фильтруем задачи на сегодня
        today_tasks = []
        current_task = None
        
        for task in tasks:
            if task['scheduled_time']:
                if task['scheduled_time'] == current_time:
                    current_task = task
                elif task['scheduled_time'] <= current_time:
                    today_tasks.append(task)
        
        text = f"🕐 Текущее время: {current_time}\n\n"
        
        if current_task:
            text += f"🔥 **СЕЙЧАС:** {current_task['title']}\n\n"
        
        if today_tasks:
            text += "📋 Задачи на сегодня:\n"
            for task in today_tasks:
                status_emoji = self.get_task_emoji(task)
                text += f"{status_emoji} {task['scheduled_time']} - {task['title']}\n"
        else:
            text += "Нет задач на сегодня 😊"
        
        keyboard = [
            [InlineKeyboardButton("🔄 Обновить", callback_data="current_tasks")],
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    async def main_menu_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Возврат в главное меню"""
        query = update.callback_query
        await query.answer()
        
        text = "🏠 Главное меню\n\nВыберите действие:"
        keyboard = self.get_main_menu()
        
        await query.edit_message_text(text, reply_markup=keyboard)
    
    async def send_reminder(self, user_id: int, task: Dict):
        """Отправить напоминание о задаче"""
        try:
            text = f"⏰ **Напоминание!**\n\n"
            text += f"🔥 {task['title']}\n"
            
            if task['description']:
                text += f"📝 {task['description']}\n"
            
            keyboard = [
                [InlineKeyboardButton("✅ Выполнено", callback_data=f"complete_{task['id']}")],
                [InlineKeyboardButton("📋 Все задачи", callback_data="show_tasks")]
            ]
            
            await self.app.bot.send_message(
                chat_id=user_id,
                text=text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Ошибка отправки напоминания: {e}")
    
    async def check_scheduled_tasks(self):
        """Проверить запланированные задачи"""
        current_time = datetime.now().strftime('%H:%M')
        scheduled_tasks = self.db.get_scheduled_tasks(current_time)
        
        for task in scheduled_tasks:
            await self.send_reminder(task['user_id'], task)
    
    def setup_scheduler(self):
        """Настройка планировщика задач"""
        # Проверяем задачи каждую минуту
        self.scheduler.add_job(
            self.check_scheduled_tasks,
            CronTrigger(second=0),
            id='check_tasks'
        )
        
        self.scheduler.start()
    
    async def callback_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик callback кнопок"""
        query = update.callback_query
        data = query.data
        
        if data == "show_tasks":
            await self.show_tasks(update, context)
        elif data == "create_task":
            await self.create_task_menu(update, context)
        elif data == "current_tasks":
            await self.current_tasks(update, context)
        elif data == "main_menu":
            await self.main_menu_callback(update, context)
        elif data.startswith("task_"):
            await self.task_detail(update, context)
        elif data.startswith("complete_"):
            await self.complete_task(update, context)
        elif data.startswith("reopen_"):
            await self.reopen_task(update, context)
        else:
            await query.answer("Функция в разработке...")
    
    def run(self):
        """Запуск бота"""
        # Создаем приложение
        self.app = Application.builder().token(self.token).build()
        
        # Добавляем обработчики
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CallbackQueryHandler(self.callback_handler))
        
        # Настраиваем планировщик
        self.setup_scheduler()
        
        # Запускаем бота
        logger.info("Бот запущен!")
        self.app.run_polling()

if __name__ == "__main__":
    bot = TaskBot()
    bot.run()