import asyncio
import logging
from datetime import datetime, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from database import DatabaseManager
from config import TELEGRAM_TOKEN, DATABASE_PATH
from scheduler import ReminderScheduler
from utils import (
    validate_time_format, format_time_display, get_frequency_display,
    get_plan_type_display, format_plan_display, get_current_time,
    get_greeting, format_statistics, sanitize_input, is_valid_plan_name
)
from preset_plans import get_preset_plans, get_all_categories, get_category_display_name
import threading
import time as time_module

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class PersonalAIAssistant:
    def __init__(self):
        self.db = DatabaseManager(DATABASE_PATH)
        self.application = None
        self.scheduler = None
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        user = update.effective_user
        self.db.add_user(user.id, user.username, user.first_name)
        
        # Настраиваем напоминания для нового пользователя
        if self.scheduler:
            self.scheduler.setup_user_reminders(user.id)
        
        welcome_text = f"""
🤖 Привет, {user.first_name}! Я твой персональный ИИ-помощник.

Я помогу тебе:
• Отслеживать привычки и планы
• Напоминать о важных делах
• Планировать день
• Анализировать твои привычки

Используй /menu для доступа к основным функциям.
        """
        
        await update.message.reply_text(welcome_text)
    
    async def menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Главное меню"""
        keyboard = [
            [InlineKeyboardButton("📋 Мои планы", callback_data="my_plans")],
            [InlineKeyboardButton("➕ Создать план", callback_data="create_plan")],
            [InlineKeyboardButton("⏰ Настройки времени", callback_data="time_settings")],
            [InlineKeyboardButton("📊 Статистика", callback_data="statistics")],
            [InlineKeyboardButton("❓ Помощь", callback_data="help")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "🏠 Главное меню",
            reply_markup=reply_markup
        )
    
    async def show_plans(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать планы пользователя"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        plans = self.db.get_today_plans(user_id)
        
        if not plans:
            text = "📝 У тебя пока нет планов на сегодня.\n\nИспользуй 'Создать план' чтобы добавить новые задачи."
            keyboard = [
                [InlineKeyboardButton("➕ Создать план", callback_data="create_plan")],
                [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
            ]
        else:
            text = "📋 Твои планы на сегодня:\n\n"
            keyboard_buttons = []
            
            for i, plan in enumerate(plans, 1):
                status = "✅" if plan['is_completed'] else "⏰"
                time_str = f" в {plan['time']}" if plan['time'] else ""
                text += f"{i}. {status} {plan['name']}{time_str}\n"
                
                # Добавляем кнопку для переключения статуса
                button_text = f"✅ {plan['name']}" if plan['is_completed'] else f"⏰ {plan['name']}"
                keyboard_buttons.append([InlineKeyboardButton(
                    button_text, 
                    callback_data=f"toggle_plan_{plan['id']}"
                )])
            
            keyboard_buttons.extend([
                [InlineKeyboardButton("🔄 Обновить", callback_data="my_plans")],
                [InlineKeyboardButton("➕ Создать план", callback_data="create_plan")],
                [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
            ])
            keyboard = keyboard_buttons
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def create_plan_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Меню создания плана"""
        query = update.callback_query
        await query.answer()
        
        text = """
➕ Создание нового плана

Выбери способ создания:
        """
        
        keyboard = [
            [InlineKeyboardButton("⚡ Быстрые планы", callback_data="quick_plans")],
            [InlineKeyboardButton("🎯 Создать свой", callback_data="custom_plan")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def show_quick_plans(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать быстрые планы"""
        query = update.callback_query
        await query.answer()
        
        text = """
⚡ Быстрые планы

Выбери категорию для добавления готовых планов:
        """
        
        keyboard = []
        for category in get_all_categories():
            display_name = get_category_display_name(category)
            keyboard.append([InlineKeyboardButton(display_name, callback_data=f"quick_{category}")])
        
        keyboard.append([InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def show_custom_plan_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Меню создания собственного плана"""
        query = update.callback_query
        await query.answer()
        
        text = """
🎯 Создание собственного плана

Выбери тип плана:
        """
        
        keyboard = [
            [InlineKeyboardButton("🌅 Утренние дела", callback_data="plan_type_morning")],
            [InlineKeyboardButton("🏃 Физические упражнения", callback_data="plan_type_exercise")],
            [InlineKeyboardButton("📚 Обучение", callback_data="plan_type_study")],
            [InlineKeyboardButton("💼 Работа", callback_data="plan_type_work")],
            [InlineKeyboardButton("🏠 Домашние дела", callback_data="plan_type_home")],
            [InlineKeyboardButton("🎯 Другое", callback_data="plan_type_other")],
            [InlineKeyboardButton("🔙 Назад", callback_data="create_plan")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def handle_plan_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка выбора типа плана"""
        query = update.callback_query
        await query.answer()
        
        plan_types = {
            'plan_type_morning': '🌅 Утренние дела',
            'plan_type_exercise': '🏃 Физические упражнения',
            'plan_type_study': '📚 Обучение',
            'plan_type_work': '💼 Работа',
            'plan_type_home': '🏠 Домашние дела',
            'plan_type_other': '🎯 Другое'
        }
        
        plan_type = query.data
        context.user_data['plan_type'] = plan_type
        
        text = f"""
➕ Создание плана: {plan_types[plan_type]}

Теперь введи название плана:
        """
        
        await query.edit_message_text(text)
        context.user_data['waiting_for_plan_name'] = True
    
    async def handle_plan_name(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ввода названия плана"""
        if not context.user_data.get('waiting_for_plan_name'):
            return
        
        plan_name = sanitize_input(update.message.text)
        
        if not is_valid_plan_name(plan_name):
            await update.message.reply_text(
                "❌ Название плана должно содержать от 2 до 100 символов. Попробуйте еще раз:"
            )
            return
        
        context.user_data['plan_name'] = plan_name
        context.user_data['waiting_for_plan_name'] = False
        
        text = f"""
📝 Название: {plan_name}

Теперь выбери время выполнения:
        """
        
        keyboard = [
            [InlineKeyboardButton("⏰ Указать время", callback_data="set_time")],
            [InlineKeyboardButton("🚫 Без времени", callback_data="no_time")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(text, reply_markup=reply_markup)
    
    async def handle_time_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка выбора времени"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "no_time":
            context.user_data['plan_time'] = None
            await self.show_frequency_menu(update, context)
        elif query.data == "set_time":
            text = """
⏰ Введи время в формате ЧЧ:ММ (например, 17:00):
            """
            await query.edit_message_text(text)
            context.user_data['waiting_for_time'] = True
    
    async def handle_time_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ввода времени"""
        if not context.user_data.get('waiting_for_time'):
            return
        
        time_str = sanitize_input(update.message.text)
        
        if not validate_time_format(time_str):
            await update.message.reply_text(
                "❌ Неверный формат времени. Введи время в формате ЧЧ:ММ (например, 17:00):"
            )
            return
        
        context.user_data['plan_time'] = time_str
        context.user_data['waiting_for_time'] = False
        
        await self.show_frequency_menu(update, context)
    
    async def show_frequency_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню выбора частоты"""
        text = """
🔄 Как часто выполнять этот план?
        """
        
        keyboard = [
            [InlineKeyboardButton("📅 Каждый день", callback_data="freq_daily")],
            [InlineKeyboardButton("📆 Раз в неделю", callback_data="freq_weekly")],
            [InlineKeyboardButton("📊 Раз в месяц", callback_data="freq_monthly")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup)
        else:
            await update.message.reply_text(text, reply_markup=reply_markup)
    
    async def handle_quick_plans(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка быстрых планов"""
        query = update.callback_query
        await query.answer()
        
        category = query.data.replace("quick_", "")
        preset_plans = get_preset_plans(category)
        user_id = query.from_user.id
        
        if not preset_plans:
            await query.edit_message_text("❌ Планы для этой категории не найдены")
            return
        
        # Добавляем все планы из категории
        added_plans = []
        for plan_data in preset_plans:
            plan_id = self.db.add_plan(
                user_id=user_id,
                name=plan_data['name'],
                description=plan_data.get('description'),
                time=plan_data['time'],
                frequency=plan_data['frequency']
            )
            added_plans.append(plan_data['name'])
        
        # Обновляем напоминания
        if self.scheduler:
            self.scheduler.refresh_user_reminders(user_id)
        
        text = f"""
✅ Добавлено {len(added_plans)} планов из категории "{get_category_display_name(category)}":

"""
        for plan_name in added_plans:
            text += f"• {plan_name}\n"
        
        text += "\nВсе планы добавлены в твой список!"
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои планы", callback_data="my_plans")],
            [InlineKeyboardButton("➕ Добавить еще", callback_data="quick_plans")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def handle_frequency_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка выбора частоты"""
        query = update.callback_query
        await query.answer()
        
        frequency_map = {
            'freq_daily': 'daily',
            'freq_weekly': 'weekly',
            'freq_monthly': 'monthly'
        }
        
        frequency = frequency_map[query.data]
        context.user_data['plan_frequency'] = frequency
        
        # Сохраняем план
        user_id = query.from_user.id
        plan_name = context.user_data.get('plan_name')
        plan_time = context.user_data.get('plan_time')
        
        plan_id = self.db.add_plan(
            user_id=user_id,
            name=plan_name,
            time=plan_time,
            frequency=frequency
        )
        
        # Обновляем напоминания
        if self.scheduler:
            self.scheduler.refresh_user_reminders(user_id)
        
        # Очищаем временные данные
        context.user_data.pop('plan_type', None)
        context.user_data.pop('plan_name', None)
        context.user_data.pop('plan_time', None)
        context.user_data.pop('plan_frequency', None)
        
        text = f"""
✅ План "{plan_name}" успешно создан!

ID плана: {plan_id}
Время: {format_time_display(plan_time) if plan_time else 'Не указано'}
Частота: {get_frequency_display(frequency)}
        """
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои планы", callback_data="my_plans")],
            [InlineKeyboardButton("➕ Создать еще", callback_data="create_plan")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def handle_plan_toggle(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Переключение статуса плана"""
        query = update.callback_query
        await query.answer()
        
        if not query.data.startswith('toggle_plan_'):
            return
        
        plan_id = int(query.data.split('_')[2])
        user_id = query.from_user.id
        
        new_status = self.db.toggle_plan_completion(user_id, plan_id)
        status_text = "выполнен" if new_status else "не выполнен"
        
        # Показываем уведомление
        emoji = "🎉" if new_status else "⏰"
        await query.answer(f"{emoji} План отмечен как {status_text}")
        
        # Обновляем напоминания
        if self.scheduler:
            self.scheduler.refresh_user_reminders(user_id)
        
        # Обновляем список планов
        await self.show_plans(update, context)
    
    async def time_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки времени"""
        query = update.callback_query
        await query.answer()
        
        user = self.db.get_user(query.from_user.id)
        
        text = f"""
⏰ Настройки времени

Текущие настройки:
• Время подъема: {user['wake_up_time']}
• Время напоминания: {user['reminder_time']}

Выбери что изменить:
        """
        
        keyboard = [
            [InlineKeyboardButton("🌅 Время подъема", callback_data="set_wake_time")],
            [InlineKeyboardButton("🔔 Время напоминания", callback_data="set_reminder_time")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def handle_time_setting(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка настройки времени"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "set_wake_time":
            context.user_data['setting_wake_time'] = True
            text = "🌅 Введи время подъема в формате ЧЧ:ММ (например, 04:10):"
        elif query.data == "set_reminder_time":
            context.user_data['setting_reminder_time'] = True
            text = "🔔 Введи время напоминания в формате ЧЧ:ММ (например, 04:20):"
        else:
            return
        
        await query.edit_message_text(text)
    
    async def handle_time_input_setting(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ввода времени для настроек"""
        if not (context.user_data.get('setting_wake_time') or context.user_data.get('setting_reminder_time')):
            return
        
        time_str = sanitize_input(update.message.text)
        
        if not validate_time_format(time_str):
            await update.message.reply_text(
                "❌ Неверный формат времени. Введи время в формате ЧЧ:ММ (например, 04:10):"
            )
            return
        
        user_id = update.effective_user.id
        
        if context.user_data.get('setting_wake_time'):
            self.db.update_user_schedule(user_id, wake_up_time=time_str)
            context.user_data['setting_wake_time'] = False
            message = f"✅ Время подъема установлено: {format_time_display(time_str)}"
        else:
            self.db.update_user_schedule(user_id, reminder_time=time_str)
            context.user_data['setting_reminder_time'] = False
            message = f"✅ Время напоминания установлено: {format_time_display(time_str)}"
        
        # Обновляем напоминания
        if self.scheduler:
            self.scheduler.refresh_user_reminders(user_id)
        
        await update.message.reply_text(message)
        
        # Возвращаемся к настройкам
        await self.time_settings(update, context)
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка callback запросов"""
        query = update.callback_query
        
        if query.data == "main_menu":
            await self.menu(update, context)
        elif query.data == "my_plans":
            await self.show_plans(update, context)
        elif query.data == "create_plan":
            await self.create_plan_menu(update, context)
        elif query.data == "quick_plans":
            await self.show_quick_plans(update, context)
        elif query.data == "custom_plan":
            await self.show_custom_plan_menu(update, context)
        elif query.data.startswith("quick_"):
            await self.handle_quick_plans(update, context)
        elif query.data.startswith("plan_type_"):
            await self.handle_plan_type(update, context)
        elif query.data in ["set_time", "no_time"]:
            await self.handle_time_selection(update, context)
        elif query.data.startswith("freq_"):
            await self.handle_frequency_selection(update, context)
        elif query.data == "time_settings":
            await self.time_settings(update, context)
        elif query.data in ["set_wake_time", "set_reminder_time"]:
            await self.handle_time_setting(update, context)
        elif query.data.startswith("toggle_plan_"):
            await self.handle_plan_toggle(update, context)
        elif query.data == "help":
            await self.show_help(update, context)
        elif query.data == "statistics":
            await self.show_statistics(update, context)
    
    async def show_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать справку"""
        query = update.callback_query
        await query.answer()
        
        text = """
❓ Справка по боту

🤖 Основные команды:
/start - Начать работу с ботом
/menu - Главное меню
/help - Эта справка

📋 Функции:
• Создание и управление планами
• Напоминания по времени
• Отслеживание привычек
• Статистика выполнения

⏰ Время:
• Формат времени: ЧЧ:ММ (например, 17:00)
• Напоминания приходят автоматически
• Можно настроить время подъема и напоминаний

🔄 Частота планов:
• Ежедневно - каждый день
• Еженедельно - раз в неделю
• Ежемесячно - раз в месяц
        """
        
        keyboard = [[InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def show_statistics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать статистику"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        plans = self.db.get_plans(user_id, active_only=False)
        
        text = format_statistics(plans)
        
        keyboard = [[InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстовых сообщений"""
        if context.user_data.get('waiting_for_plan_name'):
            await self.handle_plan_name(update, context)
        elif context.user_data.get('waiting_for_time'):
            await self.handle_time_input(update, context)
        elif context.user_data.get('setting_wake_time') or context.user_data.get('setting_reminder_time'):
            await self.handle_time_input_setting(update, context)
        else:
            await update.message.reply_text(
                "Используй /menu для доступа к функциям бота."
            )
    
    def start_scheduler(self):
        """Запуск планировщика напоминаний"""
        self.scheduler = ReminderScheduler(self.application)
        self.scheduler.start()
    
    def stop_scheduler(self):
        """Остановка планировщика"""
        if self.scheduler:
            self.scheduler.stop()
    
    def setup_reminders(self):
        """Настройка напоминаний для всех пользователей"""
        logger.info("Настройка напоминаний...")
        # Напоминания настраиваются автоматически при создании пользователя
    
    def run(self):
        """Запуск бота"""
        # Создаем приложение
        self.application = Application.builder().token(TELEGRAM_TOKEN).build()
        
        # Добавляем обработчики
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("menu", self.menu))
        self.application.add_handler(CommandHandler("help", self.show_help))
        self.application.add_handler(CallbackQueryHandler(self.handle_callback))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Запускаем планировщик
        self.start_scheduler()
        self.setup_reminders()
        
        # Запускаем бота
        logger.info("Запуск бота...")
        self.application.run_polling()

if __name__ == "__main__":
    bot = PersonalAIAssistant()
    try:
        bot.run()
    except KeyboardInterrupt:
        logger.info("Остановка бота...")
        bot.stop_scheduler()