import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from datetime import datetime, timedelta
import pytz
import asyncio
import schedule
import threading
import time

from database import DatabaseManager
from ai_assistant import AIAssistant
from config import TELEGRAM_TOKEN, DATABASE_PATH, OPENAI_API_KEY, TIMEZONE

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class HabitTrackerBot:
    def __init__(self):
        self.db = DatabaseManager(DATABASE_PATH)
        self.ai = AIAssistant(OPENAI_API_KEY) if OPENAI_API_KEY else None
        self.moscow_tz = pytz.timezone('Europe/Moscow')
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user_id = update.effective_user.id
        username = update.effective_user.first_name
        
        # Инициализируем профиль пользователя
        self.db.update_user_profile(user_id)
        
        welcome_message = f"""
👋 Привет, {username}! 

Я твой персональный ИИ помощник для управления привычками и планами. 

🎯 Что я умею:
• Напоминать о твоих привычках по времени
• Помогать создавать и отслеживать планы
• Анализировать твои паттерны поведения
• Мотивировать и поддерживать

Используй меню ниже для навигации:
        """
        
        keyboard = self.get_main_menu_keyboard()
        await update.message.reply_text(welcome_message, reply_markup=keyboard)
    
    def get_main_menu_keyboard(self):
        """Создать главное меню"""
        keyboard = [
            [InlineKeyboardButton("📋 Мои привычки", callback_data="show_habits")],
            [InlineKeyboardButton("📅 Мои планы", callback_data="show_plans")],
            [InlineKeyboardButton("➕ Создать привычку", callback_data="create_habit")],
            [InlineKeyboardButton("➕ Создать план", callback_data="create_plan")],
            [InlineKeyboardButton("🤖 Поговорить с ИИ", callback_data="chat_ai")],
            [InlineKeyboardButton("📊 Статистика", callback_data="show_stats")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на кнопки"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        if data == "show_habits":
            await self.show_habits(query, user_id)
        elif data == "show_plans":
            await self.show_plans(query, user_id)
        elif data == "create_habit":
            await self.create_habit_menu(query, user_id)
        elif data == "create_plan":
            await self.create_plan_menu(query, user_id)
        elif data == "chat_ai":
            await self.start_ai_chat(query, user_id)
        elif data == "show_stats":
            await self.show_stats(query, user_id)
        elif data.startswith("habit_"):
            await self.handle_habit_action(query, user_id, data)
        elif data.startswith("plan_"):
            await self.handle_plan_action(query, user_id, data)
        elif data.startswith("create_habit_"):
            await self.handle_create_habit(query, user_id, data)
        elif data.startswith("create_plan_"):
            await self.handle_create_plan(query, user_id, data)
        elif data == "back_to_main":
            await query.edit_message_text("Главное меню:", reply_markup=self.get_main_menu_keyboard())
    
    async def show_habits(self, query, user_id):
        """Показать список привычек пользователя"""
        habits = self.db.get_user_habits(user_id)
        current_time = datetime.now(self.moscow_tz).strftime('%H:%M')
        
        if not habits:
            message = "У вас пока нет привычек. Создайте первую!"
            keyboard = [[InlineKeyboardButton("➕ Создать привычку", callback_data="create_habit")],
                       [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]]
        else:
            message = f"📋 Ваши привычки (время: {current_time}):\n\n"
            keyboard = []
            
            for habit in habits:
                is_completed = self.db.is_habit_completed_today(user_id, habit['id'])
                status_icon = "✅" if is_completed else "⏰"
                
                # Подсвечиваем текущую привычку по времени
                time_highlight = ""
                if habit['time'] == current_time:
                    time_highlight = " 🔥"
                
                habit_text = f"{status_icon} {habit['name']} в {habit['time']}{time_highlight}"
                message += habit_text + "\n"
                
                # Кнопка для отметки выполнения
                action = "complete" if not is_completed else "uncomplete"
                button_text = "✅ Выполнено" if not is_completed else "❌ Не выполнено"
                keyboard.append([InlineKeyboardButton(
                    button_text, 
                    callback_data=f"habit_{action}_{habit['id']}"
                )])
            
            keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def show_plans(self, query, user_id):
        """Показать список планов пользователя"""
        plans = self.db.get_user_plans(user_id)
        current_time = datetime.now(self.moscow_tz).strftime('%H:%M')
        
        if not plans:
            message = "У вас пока нет планов. Создайте первый!"
            keyboard = [[InlineKeyboardButton("➕ Создать план", callback_data="create_plan")],
                       [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]]
        else:
            message = f"📅 Ваши планы (время: {current_time}):\n\n"
            keyboard = []
            
            for plan in plans:
                is_completed = self.db.is_plan_completed_today(user_id, plan['id'])
                status_icon = "✅" if is_completed else "⏰"
                
                # Подсвечиваем текущий план по времени
                time_highlight = ""
                if plan['scheduled_time'] and plan['scheduled_time'] == current_time:
                    time_highlight = " 🔥"
                
                plan_text = f"{status_icon} {plan['title']}"
                if plan['scheduled_time']:
                    plan_text += f" в {plan['scheduled_time']}{time_highlight}"
                if plan['description']:
                    plan_text += f"\n   {plan['description']}"
                
                message += plan_text + "\n\n"
                
                # Кнопка для отметки выполнения
                action = "complete" if not is_completed else "uncomplete"
                button_text = "✅ Выполнено" if not is_completed else "❌ Не выполнено"
                keyboard.append([InlineKeyboardButton(
                    button_text, 
                    callback_data=f"plan_{action}_{plan['id']}"
                )])
            
            keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def create_habit_menu(self, query, user_id):
        """Меню создания привычки"""
        message = """
➕ Создать новую привычку

Выберите тип повторения:
        """
        
        keyboard = [
            [InlineKeyboardButton("📅 Ежедневно", callback_data="create_habit_daily")],
            [InlineKeyboardButton("📆 Еженедельно", callback_data="create_habit_weekly")],
            [InlineKeyboardButton("🗓 Ежемесячно", callback_data="create_habit_monthly")],
            [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]
        ]
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def create_plan_menu(self, query, user_id):
        """Меню создания плана"""
        message = """
➕ Создать новый план

Выберите тип повторения:
        """
        
        keyboard = [
            [InlineKeyboardButton("📅 Ежедневно", callback_data="create_plan_daily")],
            [InlineKeyboardButton("📆 Еженедельно", callback_data="create_plan_weekly")],
            [InlineKeyboardButton("🗓 Ежемесячно", callback_data="create_plan_monthly")],
            [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]
        ]
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def handle_habit_action(self, query, user_id, data):
        """Обработка действий с привычками"""
        parts = data.split('_')
        action = parts[1]
        habit_id = int(parts[2])
        
        if action == "complete":
            success = self.db.mark_habit_completed(user_id, habit_id)
            if success:
                await query.answer("✅ Привычка отмечена как выполненная!")
            else:
                await query.answer("❌ Ошибка при обновлении привычки")
        elif action == "uncomplete":
            # Здесь можно добавить логику для отмены выполнения
            await query.answer("Функция отмены выполнения будет добавлена позже")
        
        # Обновляем список привычек
        await self.show_habits(query, user_id)
    
    async def handle_plan_action(self, query, user_id, data):
        """Обработка действий с планами"""
        parts = data.split('_')
        action = parts[1]
        plan_id = int(parts[2])
        
        if action == "complete":
            success = self.db.mark_plan_completed(user_id, plan_id)
            if success:
                await query.answer("✅ План отмечен как выполненный!")
            else:
                await query.answer("❌ Ошибка при обновлении плана")
        elif action == "uncomplete":
            # Здесь можно добавить логику для отмены выполнения
            await query.answer("Функция отмены выполнения будет добавлена позже")
        
        # Обновляем список планов
        await self.show_plans(query, user_id)
    
    async def handle_create_habit(self, query, user_id, data):
        """Обработка создания привычки"""
        repeat_type = data.split('_')[2]  # daily, weekly, monthly
        
        # Сохраняем состояние для следующего сообщения
        context = query.message.chat_id
        context_data = {
            'action': 'create_habit',
            'repeat_type': repeat_type,
            'step': 'name'
        }
        
        # Сохраняем в контексте бота (в реальном приложении лучше использовать Redis)
        if not hasattr(self, 'user_contexts'):
            self.user_contexts = {}
        self.user_contexts[user_id] = context_data
        
        message = f"""
➕ Создание {repeat_type} привычки

Введите название привычки:
        """
        
        keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="back_to_main")]]
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def handle_create_plan(self, query, user_id, data):
        """Обработка создания плана"""
        repeat_type = data.split('_')[2]  # daily, weekly, monthly
        
        # Сохраняем состояние для следующего сообщения
        if not hasattr(self, 'user_contexts'):
            self.user_contexts = {}
        self.user_contexts[user_id] = {
            'action': 'create_plan',
            'repeat_type': repeat_type,
            'step': 'title'
        }
        
        message = f"""
➕ Создание {repeat_type} плана

Введите название плана:
        """
        
        keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="back_to_main")]]
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def start_ai_chat(self, query, user_id):
        """Начать диалог с ИИ"""
        if not self.ai:
            message = "ИИ помощник недоступен. Проверьте настройки API ключа."
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]]
        else:
            message = "🤖 Чат с ИИ помощником\n\nНапишите ваше сообщение:"
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]]
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def show_stats(self, query, user_id):
        """Показать статистику"""
        habits = self.db.get_user_habits(user_id)
        plans = self.db.get_user_plans(user_id)
        
        completed_habits_today = sum(1 for habit in habits 
                                   if self.db.is_habit_completed_today(user_id, habit['id']))
        completed_plans_today = sum(1 for plan in plans 
                                  if self.db.is_plan_completed_today(user_id, plan['id']))
        
        message = f"""
📊 Ваша статистика

📋 Привычки:
• Всего: {len(habits)}
• Выполнено сегодня: {completed_habits_today}

📅 Планы:
• Всего: {len(plans)}
• Выполнено сегодня: {completed_plans_today}

🎯 Прогресс: {completed_habits_today + completed_plans_today} из {len(habits) + len(plans)} задач
        """
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]]
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        user_id = update.effective_user.id
        message_text = update.message.text
        
        # Проверяем, есть ли активный контекст создания
        if hasattr(self, 'user_contexts') and user_id in self.user_contexts:
            await self.handle_creation_context(update, user_id, message_text)
            return
        
        # Если есть ИИ, обрабатываем сообщение
        if self.ai:
            ai_response = self.ai.generate_response(user_id, message_text)
            await update.message.reply_text(ai_response)
        else:
            await update.message.reply_text("ИИ помощник недоступен. Используйте меню для управления привычками и планами.")
    
    async def handle_creation_context(self, update, user_id, message_text):
        """Обработка контекста создания привычки/плана"""
        context = self.user_contexts[user_id]
        
        if context['action'] == 'create_habit':
            if context['step'] == 'name':
                # Сохраняем название и запрашиваем время
                context['name'] = message_text
                context['step'] = 'time'
                await update.message.reply_text("Введите время (формат: ЧЧ:ММ, например 04:20):")
            elif context['step'] == 'time':
                # Создаем привычку
                habit_id = self.db.add_habit(
                    user_id, 
                    context['name'], 
                    message_text, 
                    context['repeat_type']
                )
                
                # Обновляем память ИИ
                if self.ai:
                    habits = self.db.get_user_habits(user_id)
                    self.ai.update_user_habits(user_id, habits)
                
                await update.message.reply_text(f"✅ Привычка '{context['name']}' создана!")
                del self.user_contexts[user_id]
        
        elif context['action'] == 'create_plan':
            if context['step'] == 'title':
                # Сохраняем название и запрашиваем описание
                context['title'] = message_text
                context['step'] = 'description'
                await update.message.reply_text("Введите описание плана (или отправьте '-' если не нужно):")
            elif context['step'] == 'description':
                # Запрашиваем время
                context['description'] = message_text if message_text != '-' else None
                context['step'] = 'time'
                await update.message.reply_text("Введите время (формат: ЧЧ:ММ, например 17:00) или отправьте '-' если время не важно:")
            elif context['step'] == 'time':
                # Создаем план
                scheduled_time = message_text if message_text != '-' else None
                plan_id = self.db.add_plan(
                    user_id,
                    context['title'],
                    context['description'],
                    scheduled_time,
                    context['repeat_type']
                )
                
                await update.message.reply_text(f"✅ План '{context['title']}' создан!")
                del self.user_contexts[user_id]
    
    def run_notifications(self):
        """Запуск системы уведомлений"""
        def notification_worker():
            while True:
                try:
                    # Проверяем расписание каждую минуту
                    schedule.run_pending()
                    time.sleep(60)
                except Exception as e:
                    logger.error(f"Ошибка в системе уведомлений: {e}")
        
        # Запускаем в отдельном потоке
        notification_thread = threading.Thread(target=notification_worker, daemon=True)
        notification_thread.start()
    
    def setup_notifications(self, application):
        """Настройка уведомлений"""
        # Здесь можно добавить логику для отправки уведомлений
        # по расписанию пользователей
        pass
    
    def start_bot(self):
        """Запуск бота"""
        self.application = Application.builder().token(TELEGRAM_TOKEN).build()
        
        # Добавляем обработчики
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Настраиваем уведомления
        self.setup_notifications(self.application)
        self.run_notifications()
        
        # Запускаем бота
        logger.info("Запуск Telegram бота...")
        self.application.run_polling()
    
    def stop(self):
        """Остановка бота"""
        if hasattr(self, 'application'):
            self.application.stop()
        logger.info("Telegram бот остановлен")

def main():
    """Главная функция"""
    bot = HabitTrackerBot()
    
    # Создаем приложение
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CallbackQueryHandler(bot.button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    
    # Настраиваем уведомления
    bot.setup_notifications(application)
    bot.run_notifications()
    
    # Запускаем бота
    logger.info("Запуск бота...")
    application.run_polling()

if __name__ == '__main__':
    main()