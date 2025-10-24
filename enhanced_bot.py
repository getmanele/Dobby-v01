import os
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database import TaskDatabase
from task_creator import TaskCreator
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class EnhancedTaskBot:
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
            'edit': '✏️',
            'fire': '🔥',
            'red': '🔴'
        }
        
        # Инициализируем создатель задач
        self.task_creator = TaskCreator(self.db, self.emojis)
        
        # Добавляем примеры задач для демонстрации
        self.example_tasks = [
            {
                'title': 'Почистить зубы и умыться',
                'time': '04:20',
                'repeat': 'daily'
            },
            {
                'title': 'Отжимания 50 раз',
                'time': '17:00', 
                'repeat': 'daily'
            },
            {
                'title': 'Урок польского 10 мин',
                'time': '18:00',
                'repeat': 'daily'
            }
        ]
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        user = update.effective_user
        self.db.add_user(user.id, user.username)
        
        # Добавляем примеры задач для нового пользователя
        await self.add_example_tasks(user.id)
        
        welcome_text = f"""
Привет, {user.first_name}! 👋

Я твой персональный ИИ-помощник для управления делами и привычками!

🔹 Напоминаю о задачах по времени
🔹 Отслеживаю привычки и планы  
🔹 Помогаю организовать распорядок дня
🔹 Веду статистику выполнения

✨ **Уже добавил для тебя примеры задач:**
• 04:20 - Почистить зубы и умыться
• 17:00 - Отжимания 50 раз  
• 18:00 - Урок польского 10 мин

Используй меню ниже для управления:
        """
        
        keyboard = self.get_main_menu()
        await update.message.reply_text(welcome_text, reply_markup=keyboard)
    
    async def add_example_tasks(self, user_id: int):
        """Добавить примеры задач для нового пользователя"""
        # Проверяем, есть ли уже задачи у пользователя
        existing_tasks = self.db.get_user_tasks(user_id)
        if existing_tasks:
            return  # Задачи уже есть, не добавляем примеры
        
        # Добавляем примеры
        for task in self.example_tasks:
            self.db.add_task(
                user_id=user_id,
                title=task['title'],
                description="",
                scheduled_time=task['time'],
                repeat_type=task['repeat']
            )
    
    def get_main_menu(self) -> InlineKeyboardMarkup:
        """Главное меню"""
        keyboard = [
            [
                InlineKeyboardButton(f"{self.emojis['list']} Мои задачи", callback_data="show_tasks"),
                InlineKeyboardButton(f"{self.emojis['add']} Создать план", callback_data="create_task")
            ],
            [
                InlineKeyboardButton(f"{self.emojis['time']} Текущие дела", callback_data="current_tasks"),
                InlineKeyboardButton("📊 Статистика", callback_data="statistics")
            ],
            [
                InlineKeyboardButton(f"{self.emojis['settings']} Настройки", callback_data="settings"),
                InlineKeyboardButton("ℹ️ Помощь", callback_data="help")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    async def show_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать все задачи пользователя с подсветкой текущих"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        tasks = self.db.get_user_tasks(user_id)
        current_time = datetime.now().strftime('%H:%M')
        
        if not tasks:
            text = "У вас пока нет задач. Создайте первую!"
            keyboard = [[InlineKeyboardButton(f"{self.emojis['add']} Создать задачу", callback_data="create_task")]]
        else:
            text = f"📋 **Ваши задачи** (сейчас {current_time}):\n\n"
            keyboard = []
            
            # Группируем задачи по статусу
            pending_tasks = [t for t in tasks if t['status'] == 'pending']
            completed_tasks = [t for t in tasks if t['status'] == 'completed']
            
            if pending_tasks:
                text += "⏳ **Активные задачи:**\n"
                for task in pending_tasks:
                    status_emoji = self.get_task_emoji(task, current_time)
                    time_str = f" ({task['scheduled_time']})" if task['scheduled_time'] else ""
                    repeat_str = " 🔄" if task['repeat_type'] != 'once' else ""
                    
                    text += f"{status_emoji} {task['title']}{time_str}{repeat_str}\n"
                    
                    # Добавляем кнопку для каждой задачи с подсветкой
                    button_text = f"{status_emoji} {task['title'][:25]}..."
                    if len(task['title']) <= 25:
                        button_text = f"{status_emoji} {task['title']}"
                    
                    keyboard.append([
                        InlineKeyboardButton(
                            button_text, 
                            callback_data=f"task_{task['id']}"
                        )
                    ])
                text += "\n"
            
            if completed_tasks:
                text += "✅ **Выполненные сегодня:**\n"
                today = datetime.now().date()
                today_completed = [
                    t for t in completed_tasks 
                    if t.get('completed_at') and 
                    datetime.fromisoformat(t['completed_at']).date() == today
                ]
                
                for task in today_completed[-5:]:  # Показываем последние 5
                    text += f"✅ {task['title']}\n"
                
                if not today_completed:
                    text += "Пока нет выполненных задач сегодня\n"
                text += "\n"
        
        # Добавляем кнопки управления
        keyboard.extend([
            [InlineKeyboardButton(f"{self.emojis['add']} Новая задача", callback_data="create_task")],
            [InlineKeyboardButton("🔄 Обновить", callback_data="show_tasks")],
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ])
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    def get_task_emoji(self, task: Dict, current_time: str) -> str:
        """Получить эмодзи для задачи в зависимости от времени и статуса"""
        if task['status'] == 'completed':
            return '✅'
        
        if task['scheduled_time']:
            if task['scheduled_time'] == current_time:
                return '🔥'  # Текущая задача - ГОРИТ!
            elif task['scheduled_time'] < current_time:
                return '🔴'  # Просроченная
            else:
                return '⏰'  # Запланированная
        
        return '⏳'  # Обычная задача
    
    async def task_detail(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать детали задачи с расширенным функционалом"""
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
        current_time = datetime.now().strftime('%H:%M')
        status_emoji = self.get_task_emoji(task, current_time)
        
        text = f"{status_emoji} **{task['title']}**\n\n"
        
        if task['description']:
            text += f"📝 Описание: {task['description']}\n"
        
        if task['scheduled_time']:
            text += f"⏰ Время: {task['scheduled_time']}\n"
            
            # Показываем, сколько времени до/после задачи
            try:
                task_time = datetime.strptime(task['scheduled_time'], '%H:%M').time()
                current_dt = datetime.strptime(current_time, '%H:%M').time()
                
                task_minutes = task_time.hour * 60 + task_time.minute
                current_minutes = current_dt.hour * 60 + current_dt.minute
                diff_minutes = task_minutes - current_minutes
                
                if diff_minutes > 0:
                    hours, minutes = divmod(diff_minutes, 60)
                    if hours > 0:
                        text += f"⏳ Через {hours}ч {minutes}мин\n"
                    else:
                        text += f"⏳ Через {minutes} минут\n"
                elif diff_minutes == 0:
                    text += f"🔥 **СЕЙЧАС!**\n"
                else:
                    text += f"🔴 Просрочено на {abs(diff_minutes)} мин\n"
            except:
                pass
        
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
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard), 
            parse_mode='Markdown'
        )
    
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
        await query.answer("Отлично! Задача выполнена! 🎉")
        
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
    
    async def current_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать текущие задачи с акцентом на время"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        current_time = datetime.now().strftime('%H:%M')
        
        # Получаем все активные задачи
        tasks = self.db.get_user_tasks(user_id, 'pending')
        
        # Фильтруем и сортируем задачи
        current_task = None
        upcoming_tasks = []
        overdue_tasks = []
        
        for task in tasks:
            if task['scheduled_time']:
                if task['scheduled_time'] == current_time:
                    current_task = task
                elif task['scheduled_time'] > current_time:
                    upcoming_tasks.append(task)
                else:
                    overdue_tasks.append(task)
        
        # Сортируем предстоящие задачи по времени
        upcoming_tasks.sort(key=lambda x: x['scheduled_time'])
        
        text = f"🕐 **Текущее время: {current_time}**\n\n"
        
        if current_task:
            text += f"🔥 **СЕЙЧАС ДЕЛАЕМ:**\n"
            text += f"▶️ {current_task['title']}\n\n"
        
        if overdue_tasks:
            text += f"🔴 **Просроченные ({len(overdue_tasks)}):**\n"
            for task in overdue_tasks[-3:]:  # Показываем последние 3
                text += f"🔴 {task['scheduled_time']} - {task['title']}\n"
            text += "\n"
        
        if upcoming_tasks:
            text += f"⏰ **Предстоящие ({len(upcoming_tasks)}):**\n"
            for task in upcoming_tasks[:5]:  # Показываем ближайшие 5
                text += f"⏰ {task['scheduled_time']} - {task['title']}\n"
            text += "\n"
        
        if not current_task and not upcoming_tasks and not overdue_tasks:
            text += "😊 Нет запланированных задач на сегодня!\n"
            text += "Отличное время для отдыха или создания новых планов."
        
        keyboard = [
            [InlineKeyboardButton("🔄 Обновить", callback_data="current_tasks")],
            [InlineKeyboardButton("📋 Все задачи", callback_data="show_tasks")],
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard), 
            parse_mode='Markdown'
        )
    
    async def send_reminder(self, user_id: int, task: Dict):
        """Отправить напоминание о задаче"""
        try:
            text = f"⏰ **НАПОМИНАНИЕ!**\n\n"
            text += f"🔥 **{task['title']}**\n"
            
            if task['description']:
                text += f"📝 {task['description']}\n"
            
            text += f"\n⏰ Время: {task['scheduled_time']}\n"
            text += f"🔄 {self.get_repeat_text(task['repeat_type'])}"
            
            keyboard = [
                [InlineKeyboardButton("✅ Выполнено", callback_data=f"complete_{task['id']}")],
                [InlineKeyboardButton("📋 Все задачи", callback_data="show_tasks")],
                [InlineKeyboardButton("⏰ Текущие дела", callback_data="current_tasks")]
            ]
            
            await self.app.bot.send_message(
                chat_id=user_id,
                text=text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            
            logger.info(f"Отправлено напоминание пользователю {user_id}: {task['title']}")
            
        except Exception as e:
            logger.error(f"Ошибка отправки напоминания: {e}")
    
    async def check_scheduled_tasks(self):
        """Проверить запланированные задачи"""
        current_time = datetime.now().strftime('%H:%M')
        scheduled_tasks = self.db.get_scheduled_tasks(current_time)
        
        logger.info(f"Проверка задач на {current_time}, найдено: {len(scheduled_tasks)}")
        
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
        logger.info("Планировщик задач запущен")
    
    async def main_menu_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Возврат в главное меню"""
        query = update.callback_query
        await query.answer()
        
        text = "🏠 **Главное меню**\n\nВыберите действие:"
        keyboard = self.get_main_menu()
        
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode='Markdown')
    
    async def statistics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать статистику пользователя"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        all_tasks = self.db.get_user_tasks(user_id)
        
        total_tasks = len(all_tasks)
        completed_tasks = len([t for t in all_tasks if t['status'] == 'completed'])
        pending_tasks = len([t for t in all_tasks if t['status'] == 'pending'])
        
        # Статистика за сегодня
        today = datetime.now().date()
        today_completed = len([
            t for t in all_tasks 
            if t['status'] == 'completed' and 
            t.get('completed_at') and 
            datetime.fromisoformat(t['completed_at']).date() == today
        ])
        
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        text = f"📊 **Ваша статистика**\n\n"
        text += f"📋 Всего задач: {total_tasks}\n"
        text += f"✅ Выполнено: {completed_tasks}\n"
        text += f"⏳ В работе: {pending_tasks}\n"
        text += f"📈 Процент выполнения: {completion_rate:.1f}%\n\n"
        text += f"🗓 **Сегодня:**\n"
        text += f"✅ Выполнено задач: {today_completed}\n"
        
        # Добавляем мотивационное сообщение
        if completion_rate >= 80:
            text += "\n🏆 Отличная работа! Вы очень продуктивны!"
        elif completion_rate >= 60:
            text += "\n👍 Хорошие результаты! Продолжайте в том же духе!"
        elif completion_rate >= 40:
            text += "\n💪 Есть к чему стремиться! Вы на правильном пути!"
        else:
            text += "\n🌱 Начало положено! Каждая выполненная задача - это прогресс!"
        
        keyboard = [
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def help_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать помощь"""
        query = update.callback_query
        await query.answer()
        
        text = """
ℹ️ **Помощь по использованию бота**

**Основные функции:**
🔹 **Мои задачи** - просмотр всех ваших задач
🔹 **Создать план** - добавление новых задач
🔹 **Текущие дела** - задачи на сейчас
🔹 **Статистика** - ваши достижения

**Типы задач:**
⏰ **С временем** - напоминание в определенное время
🔄 **Повторяющиеся** - ежедневно, еженедельно, ежемесячно
📝 **Простые** - без привязки ко времени

**Обозначения:**
🔥 - текущая задача (сейчас!)
🔴 - просроченная задача
⏰ - запланированная задача
✅ - выполненная задача
🔄 - повторяющаяся задача

**Команды:**
/start - перезапуск бота
        """
        
        keyboard = [
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    def get_task_conversation_handler(self):
        """Создать обработчик диалогов для создания задач"""
        return ConversationHandler(
            entry_points=[
                CallbackQueryHandler(self.task_creator.start_simple_task, pattern="^create_simple$"),
                CallbackQueryHandler(self.task_creator.start_timed_task, pattern="^create_timed$"),
                CallbackQueryHandler(self.task_creator.start_recurring_task, pattern="^create_recurring$"),
            ],
            states={
                TaskCreator.WAITING_TITLE: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.task_creator.receive_title)
                ],
                TaskCreator.WAITING_TIME: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.task_creator.receive_time),
                    CallbackQueryHandler(self.task_creator.receive_time, pattern="^time_")
                ],
                TaskCreator.WAITING_REPEAT: [
                    CallbackQueryHandler(self.task_creator.receive_repeat_type, pattern="^repeat_")
                ],
            },
            fallbacks=[
                CallbackQueryHandler(self.main_menu_callback, pattern="^main_menu$"),
                CommandHandler("cancel", self.task_creator.cancel)
            ],
        )
    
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
        elif data == "statistics":
            await self.statistics(update, context)
        elif data == "help":
            await self.help_menu(update, context)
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
    
    async def create_task_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Меню создания новой задачи"""
        query = update.callback_query
        await query.answer()
        
        text = """
📝 **Создание нового плана**

Выберите тип задачи:

⏰ **С временем** - получите напоминание в определенное время
🔄 **Повторяющаяся** - ежедневно, еженедельно или ежемесячно  
📝 **Простая** - обычная задача без времени
        """
        
        keyboard = [
            [InlineKeyboardButton("⏰ С определенным временем", callback_data="create_timed")],
            [InlineKeyboardButton("🔄 Повторяющаяся задача", callback_data="create_recurring")],
            [InlineKeyboardButton("📝 Простая задача", callback_data="create_simple")],
            [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard), 
            parse_mode='Markdown'
        )
    
    def run(self):
        """Запуск бота"""
        # Создаем приложение
        self.app = Application.builder().token(self.token).build()
        
        # Добавляем обработчики
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(self.get_task_conversation_handler())
        self.app.add_handler(CallbackQueryHandler(self.callback_handler))
        
        # Настраиваем планировщик
        self.setup_scheduler()
        
        # Запускаем бота
        logger.info("🚀 Расширенный ИИ-бот для управления задачами запущен!")
        self.app.run_polling()

if __name__ == "__main__":
    bot = EnhancedTaskBot()
    bot.run()