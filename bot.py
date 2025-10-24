"""
Telegram бот для управления задачами и привычками
"""
import os
import logging
from datetime import datetime, time as dt_time
from typing import Dict, List
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters
)
from dotenv import load_dotenv

from database import TaskDatabase
from scheduler import TaskScheduler

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация базы данных
db = TaskDatabase()

# Часовой пояс
TIMEZONE = pytz.timezone(os.getenv('TIMEZONE', 'Europe/Moscow'))

# Состояния для ConversationHandler
TASK_TITLE, TASK_TIME, TASK_REPEAT = range(3)


class TaskBot:
    def __init__(self):
        self.db = db
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user = update.effective_user
        
        keyboard = [
            [KeyboardButton("📋 Мои задачи")],
            [KeyboardButton("➕ Добавить задачу"), KeyboardButton("📊 Статистика")],
            [KeyboardButton("⚙️ Настройки")]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        
        welcome_text = (
            f"👋 Привет, {user.first_name}!\n\n"
            "Я твой личный помощник для управления задачами и привычками.\n\n"
            "📌 Я помогу тебе:\n"
            "• Отслеживать ежедневные задачи\n"
            "• Напоминать о важных делах\n"
            "• Формировать полезные привычки\n"
            "• Вести статистику твоих достижений\n\n"
            "Выбери действие из меню ⬇️"
        )
        
        await update.message.reply_text(welcome_text, reply_markup=reply_markup)
    
    async def show_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показывает список задач пользователя"""
        user_id = update.effective_user.id
        
        # Получаем текущее время
        now = datetime.now(TIMEZONE)
        current_time = now.strftime("%H:%M")
        
        tasks = self.db.get_user_tasks(user_id)
        
        if not tasks:
            await update.message.reply_text(
                "📭 У тебя пока нет задач.\n\n"
                "Нажми '➕ Добавить задачу' чтобы создать первую!"
            )
            return
        
        # Создаем клавиатуру с кнопками для каждой задачи
        keyboard = []
        
        message_text = "📋 *Твои задачи на сегодня:*\n\n"
        
        for task in tasks:
            task_id = task['id']
            title = task['title']
            task_time = task['time']
            repeat_type = task['repeat_type']
            
            # Проверяем, выполнена ли задача сегодня
            is_completed = self.db.is_task_completed_today(task_id)
            
            # Определяем эмодзи для статуса
            if is_completed:
                status_emoji = "✅"
            elif task_time == current_time or task_time < current_time:
                status_emoji = "🔔"  # Текущая или просроченная
            else:
                status_emoji = "⏰"
            
            # Добавляем информацию о повторении
            repeat_info = {
                'daily': 'Каждый день',
                'weekly': 'Раз в неделю',
                'monthly': 'Раз в месяц',
                'once': 'Однократно'
            }.get(repeat_type, repeat_type)
            
            task_text = f"{status_emoji} {task_time} - {title}"
            if task.get('description'):
                task_text += f"\n   _{task['description']}_"
            task_text += f"\n   📅 {repeat_info}\n"
            
            message_text += task_text + "\n"
            
            # Кнопка для переключения статуса задачи
            button_text = f"{'✅' if is_completed else '⬜️'} {task_time} {title[:20]}"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=f"toggle_{task_id}")])
        
        # Добавляем кнопку "Удалить задачу"
        keyboard.append([InlineKeyboardButton("🗑 Удалить задачу", callback_data="delete_menu")])
        keyboard.append([InlineKeyboardButton("🔄 Обновить", callback_data="refresh_tasks")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            message_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на кнопки"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data.startswith("toggle_"):
            # Переключение статуса задачи
            task_id = int(data.split("_")[1])
            is_completed = self.db.toggle_task_completion(task_id)
            
            user_id = update.effective_user.id
            if is_completed:
                self.db.update_user_stats(user_id)
                await query.answer("✅ Задача выполнена! Отличная работа! 🎉")
            else:
                await query.answer("⬜️ Отметка о выполнении снята")
            
            # Обновляем сообщение со списком задач
            await self.refresh_tasks_callback(update, context)
        
        elif data == "refresh_tasks":
            await self.refresh_tasks_callback(update, context)
        
        elif data == "delete_menu":
            await self.show_delete_menu(update, context)
        
        elif data.startswith("delete_"):
            task_id = int(data.split("_")[1])
            await self.delete_task_confirm(update, context, task_id)
        
        elif data.startswith("confirm_delete_"):
            task_id = int(data.split("_")[2])
            self.db.delete_task(task_id)
            await query.answer("🗑 Задача удалена")
            await self.refresh_tasks_callback(update, context)
        
        elif data == "cancel_delete":
            await query.answer("Отменено")
            await self.refresh_tasks_callback(update, context)
    
    async def refresh_tasks_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обновляет список задач в текущем сообщении"""
        query = update.callback_query
        user_id = update.effective_user.id
        
        now = datetime.now(TIMEZONE)
        current_time = now.strftime("%H:%M")
        
        tasks = self.db.get_user_tasks(user_id)
        
        if not tasks:
            await query.edit_message_text("📭 У тебя пока нет задач.")
            return
        
        keyboard = []
        message_text = "📋 *Твои задачи на сегодня:*\n\n"
        
        for task in tasks:
            task_id = task['id']
            title = task['title']
            task_time = task['time']
            repeat_type = task['repeat_type']
            
            is_completed = self.db.is_task_completed_today(task_id)
            
            if is_completed:
                status_emoji = "✅"
            elif task_time == current_time or task_time < current_time:
                status_emoji = "🔔"
            else:
                status_emoji = "⏰"
            
            repeat_info = {
                'daily': 'Каждый день',
                'weekly': 'Раз в неделю',
                'monthly': 'Раз в месяц',
                'once': 'Однократно'
            }.get(repeat_type, repeat_type)
            
            task_text = f"{status_emoji} {task_time} - {title}"
            if task.get('description'):
                task_text += f"\n   _{task['description']}_"
            task_text += f"\n   📅 {repeat_info}\n"
            
            message_text += task_text + "\n"
            
            button_text = f"{'✅' if is_completed else '⬜️'} {task_time} {title[:20]}"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=f"toggle_{task_id}")])
        
        keyboard.append([InlineKeyboardButton("🗑 Удалить задачу", callback_data="delete_menu")])
        keyboard.append([InlineKeyboardButton("🔄 Обновить", callback_data="refresh_tasks")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            message_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_delete_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показывает меню для удаления задач"""
        query = update.callback_query
        user_id = update.effective_user.id
        
        tasks = self.db.get_user_tasks(user_id)
        
        if not tasks:
            await query.answer("Нет задач для удаления")
            return
        
        keyboard = []
        message_text = "🗑 *Выбери задачу для удаления:*\n\n"
        
        for task in tasks:
            task_id = task['id']
            title = task['title']
            task_time = task['time']
            
            message_text += f"⏰ {task_time} - {title}\n"
            keyboard.append([InlineKeyboardButton(f"❌ {task_time} {title}", callback_data=f"delete_{task_id}")])
        
        keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="refresh_tasks")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            message_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def delete_task_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE, task_id: int):
        """Подтверждение удаления задачи"""
        query = update.callback_query
        
        task = self.db.get_task_by_id(task_id)
        
        if not task:
            await query.answer("Задача не найдена")
            return
        
        keyboard = [
            [InlineKeyboardButton("✅ Да, удалить", callback_data=f"confirm_delete_{task_id}")],
            [InlineKeyboardButton("❌ Отмена", callback_data="cancel_delete")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        message_text = (
            f"❓ Удалить задачу?\n\n"
            f"⏰ {task['time']}\n"
            f"📝 {task['title']}\n"
        )
        
        await query.edit_message_text(message_text, reply_markup=reply_markup)
    
    async def add_task_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало процесса добавления задачи"""
        await update.message.reply_text(
            "➕ *Добавление новой задачи*\n\n"
            "Введи название задачи:\n"
            "(например: 'Почистить зубы и умыться' или 'Отжимания 50 раз')\n\n"
            "Отправь /cancel для отмены",
            parse_mode='Markdown'
        )
        return TASK_TITLE
    
    async def add_task_title(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Сохраняет название задачи и запрашивает время"""
        context.user_data['new_task_title'] = update.message.text
        
        await update.message.reply_text(
            "⏰ Во сколько напомнить?\n\n"
            "Введи время в формате ЧЧ:ММ\n"
            "Например: 04:20 или 17:00\n\n"
            "Отправь /cancel для отмены"
        )
        return TASK_TIME
    
    async def add_task_time(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Сохраняет время и запрашивает тип повторения"""
        time_text = update.message.text.strip()
        
        # Валидация формата времени
        try:
            hours, minutes = map(int, time_text.split(':'))
            if not (0 <= hours <= 23 and 0 <= minutes <= 59):
                raise ValueError
            time_str = f"{hours:02d}:{minutes:02d}"
        except:
            await update.message.reply_text(
                "❌ Неверный формат времени!\n\n"
                "Используй формат ЧЧ:ММ (например: 04:20)"
            )
            return TASK_TIME
        
        context.user_data['new_task_time'] = time_str
        
        keyboard = [
            [InlineKeyboardButton("📅 Каждый день", callback_data="repeat_daily")],
            [InlineKeyboardButton("📆 Раз в неделю", callback_data="repeat_weekly")],
            [InlineKeyboardButton("📌 Раз в месяц", callback_data="repeat_monthly")],
            [InlineKeyboardButton("1️⃣ Однократно", callback_data="repeat_once")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "🔄 Как часто повторять задачу?",
            reply_markup=reply_markup
        )
        return TASK_REPEAT
    
    async def add_task_repeat(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Сохраняет задачу в базу данных"""
        query = update.callback_query
        await query.answer()
        
        repeat_type = query.data.split("_")[1]
        
        user_id = update.effective_user.id
        title = context.user_data['new_task_title']
        time_str = context.user_data['new_task_time']
        
        task_id = self.db.add_task(user_id, title, time_str, repeat_type)
        
        repeat_text = {
            'daily': 'каждый день',
            'weekly': 'раз в неделю',
            'monthly': 'раз в месяц',
            'once': 'однократно'
        }.get(repeat_type, repeat_type)
        
        await query.edit_message_text(
            f"✅ *Задача добавлена!*\n\n"
            f"📝 {title}\n"
            f"⏰ {time_str}\n"
            f"🔄 {repeat_text}\n\n"
            f"Я напомню тебе в нужное время! 🔔",
            parse_mode='Markdown'
        )
        
        # Очищаем временные данные
        context.user_data.clear()
        
        return ConversationHandler.END
    
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Отмена текущей операции"""
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Операция отменена.\n\n"
            "Используй меню для выбора действия."
        )
        return ConversationHandler.END
    
    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показывает статистику пользователя"""
        user_id = update.effective_user.id
        stats = self.db.get_user_stats(user_id)
        
        tasks = self.db.get_user_tasks(user_id)
        total_tasks = len(tasks)
        completed_today = sum(1 for task in tasks if self.db.is_task_completed_today(task['id']))
        
        message_text = (
            "📊 *Твоя статистика*\n\n"
            f"✅ Всего выполнено: {stats['total_completed']}\n"
            f"📋 Задач на сегодня: {total_tasks}\n"
            f"✔️ Выполнено сегодня: {completed_today}/{total_tasks}\n"
        )
        
        if completed_today == total_tasks and total_tasks > 0:
            message_text += "\n🎉 Все задачи на сегодня выполнены! Молодец!"
        
        await update.message.reply_text(message_text, parse_mode='Markdown')
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений из кнопок меню"""
        text = update.message.text
        
        if text == "📋 Мои задачи":
            await self.show_tasks(update, context)
        elif text == "➕ Добавить задачу":
            await self.add_task_start(update, context)
        elif text == "📊 Статистика":
            await self.show_stats(update, context)
        elif text == "⚙️ Настройки":
            await update.message.reply_text(
                "⚙️ Настройки\n\n"
                "Здесь будут доступны настройки бота.\n"
                "Пока эта функция в разработке."
            )


def main():
    """Запуск бота"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN не найден в .env файле!")
        return
    
    # Создаем приложение
    application = Application.builder().token(token).build()
    
    bot = TaskBot()
    
    # Инициализируем и запускаем планировщик задач
    scheduler = TaskScheduler(token, db)
    scheduler.start()
    
    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", bot.start))
    
    # ConversationHandler для добавления задач
    add_task_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^➕ Добавить задачу$"), bot.add_task_start)],
        states={
            TASK_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, bot.add_task_title)],
            TASK_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, bot.add_task_time)],
            TASK_REPEAT: [CallbackQueryHandler(bot.add_task_repeat, pattern="^repeat_")]
        },
        fallbacks=[CommandHandler("cancel", bot.cancel)]
    )
    
    application.add_handler(add_task_conv)
    application.add_handler(CallbackQueryHandler(bot.button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_text))
    
    # Запускаем бота
    logger.info("Бот запущен! Планировщик активен.")
    
    try:
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки")
    finally:
        scheduler.stop()


if __name__ == '__main__':
    main()
