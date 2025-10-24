import asyncio
import logging
from datetime import datetime, time as dt_time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from database import DatabaseManager
from scheduler import HabitScheduler
from ai_memory import AIMemory
from config import BOT_TOKEN, DATABASE_PATH, DEFAULT_HABITS

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class HabitBot:
    def __init__(self):
        self.db = DatabaseManager(DATABASE_PATH)
        self.ai_memory = AIMemory(self.db)
        self.scheduler = None
        self.application = None
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user_id = update.effective_user.id
        
        # Инициализируем пользователя в базе данных
        self.db.update_user_data(user_id)
        
        # Инициализируем дефолтные привычки, если их нет
        existing_habits = self.db.get_habits()
        if not existing_habits:
            for habit in DEFAULT_HABITS:
                self.db.add_habit(habit['name'], habit['time'])
        
        # Получаем персонализированное приветствие
        personalized_greeting = self.ai_memory.get_personalized_message(user_id, "general")
        
        welcome_text = f"""
🤖 Добро пожаловать в ваш персональный ИИ-помощник для управления делами!

{personalized_greeting}

Используйте меню ниже для навигации:
        """
        
        keyboard = self.get_main_menu_keyboard()
        await update.message.reply_text(welcome_text, reply_markup=keyboard)
    
    async def ai_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /ai"""
        user_id = update.effective_user.id
        
        # Получаем анализ от ИИ
        patterns = self.ai_memory.analyze_user_patterns(user_id)
        
        ai_message = f"""
🤖 Анализ ваших привычек:

📊 Статистика:
• Процент выполнения: {patterns['completion_rate']:.1%}
• Активные часы: {', '.join(patterns['most_active_hours'])}
• Типы привычек: {', '.join(patterns['favorite_habit_types'])}

💡 Рекомендации:
{chr(10).join(patterns['suggestions'])}

🎯 Персонализированное сообщение:
{self.ai_memory.get_personalized_message(user_id, 'motivation')}
        """
        
        await update.message.reply_text(ai_message)
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /stats"""
        await self.show_stats(update, context)
    
    def get_main_menu_keyboard(self):
        """Создать главное меню"""
        keyboard = [
            [InlineKeyboardButton("📋 Мои привычки", callback_data="show_habits")],
            [InlineKeyboardButton("📅 Мои планы", callback_data="show_plans")],
            [InlineKeyboardButton("➕ Создать план", callback_data="create_plan")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")],
            [InlineKeyboardButton("📊 Статистика", callback_data="stats")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    def get_habits_keyboard(self):
        """Создать клавиатуру с привычками"""
        habits = self.db.get_habits()
        keyboard = []
        
        for habit in habits:
            status = self.db.get_habit_status(habit['id'])
            status_icon = "✅" if status == 'completed' else "⏳"
            button_text = f"{status_icon} {habit['name']} ({habit['time']})"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=f"toggle_habit_{habit['id']}")])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="main_menu")])
        return InlineKeyboardMarkup(keyboard)
    
    def get_plans_keyboard(self):
        """Создать клавиатуру с планами"""
        plans = self.db.get_plans()
        keyboard = []
        
        for plan in plans:
            status_icon = "📋"
            button_text = f"{status_icon} {plan['name']} ({plan['scheduled_time']})"
            keyboard.append([InlineKeyboardButton(button_text, callback_data=f"toggle_plan_{plan['id']}")])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="main_menu")])
        return InlineKeyboardMarkup(keyboard)
    
    def get_create_plan_keyboard(self):
        """Создать клавиатуру для создания плана"""
        keyboard = [
            [InlineKeyboardButton("📅 Выбрать дату", callback_data="select_date")],
            [InlineKeyboardButton("🕐 Выбрать время", callback_data="select_time")],
            [InlineKeyboardButton("🔄 Тип повторения", callback_data="select_repeat")],
            [InlineKeyboardButton("💾 Сохранить план", callback_data="save_plan")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    def get_repeat_type_keyboard(self):
        """Создать клавиатуру для выбора типа повторения"""
        keyboard = [
            [InlineKeyboardButton("🔄 Каждый день", callback_data="repeat_daily")],
            [InlineKeyboardButton("📅 Раз в неделю", callback_data="repeat_weekly")],
            [InlineKeyboardButton("📆 Раз в месяц", callback_data="repeat_monthly")],
            [InlineKeyboardButton("🎯 Один раз", callback_data="repeat_once")],
            [InlineKeyboardButton("🔙 Назад", callback_data="create_plan")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    def get_time_selection_keyboard(self):
        """Создать клавиатуру для выбора времени"""
        keyboard = []
        # Создаем кнопки для популярных времен
        popular_times = [
            "06:00", "07:00", "08:00", "09:00", "10:00",
            "12:00", "14:00", "16:00", "18:00", "20:00", "22:00"
        ]
        
        for i in range(0, len(popular_times), 3):
            row = []
            for j in range(3):
                if i + j < len(popular_times):
                    time = popular_times[i + j]
                    row.append(InlineKeyboardButton(time, callback_data=f"time_{time}"))
            keyboard.append(row)
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="create_plan")])
        return InlineKeyboardMarkup(keyboard)
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на кнопки"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data == "main_menu":
            await query.edit_message_text(
                "🏠 Главное меню",
                reply_markup=self.get_main_menu_keyboard()
            )
        
        elif data == "show_habits":
            habits_text = "📋 Ваши привычки:\n\n"
            habits = self.db.get_habits()
            
            if not habits:
                habits_text += "У вас пока нет привычек. Создайте первую!"
            else:
                for habit in habits:
                    status = self.db.get_habit_status(habit['id'])
                    status_icon = "✅" if status == 'completed' else "⏳"
                    habits_text += f"{status_icon} {habit['name']} в {habit['time']}\n"
            
            await query.edit_message_text(
                habits_text,
                reply_markup=self.get_habits_keyboard()
            )
        
        elif data == "show_plans":
            plans_text = "📅 Ваши планы:\n\n"
            plans = self.db.get_plans()
            
            if not plans:
                plans_text += "У вас пока нет планов. Создайте первый!"
            else:
                for plan in plans:
                    plans_text += f"📋 {plan['name']} - {plan['scheduled_time']}\n"
            
            await query.edit_message_text(
                plans_text,
                reply_markup=self.get_plans_keyboard()
            )
        
        elif data == "create_plan":
            await query.edit_message_text(
                "➕ Создание нового плана\n\nВыберите параметры:",
                reply_markup=self.get_create_plan_keyboard()
            )
        
        elif data == "select_repeat":
            await query.edit_message_text(
                "🔄 Выберите тип повторения:",
                reply_markup=self.get_repeat_type_keyboard()
            )
        
        elif data == "select_time":
            await query.edit_message_text(
                "🕐 Выберите время:",
                reply_markup=self.get_time_selection_keyboard()
            )
        
        elif data.startswith("repeat_"):
            repeat_type = data.split("_")[1]
            # Сохраняем тип повторения в контексте
            context.user_data['plan_repeat_type'] = repeat_type
            await query.edit_message_text(
                f"✅ Тип повторения: {repeat_type}\n\nТеперь выберите время:",
                reply_markup=self.get_time_selection_keyboard()
            )
        
        elif data.startswith("time_"):
            selected_time = data.split("_")[1]
            context.user_data['plan_time'] = selected_time
            await query.edit_message_text(
                f"✅ Время: {selected_time}\n\nВведите название плана:",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔙 Назад", callback_data="create_plan")
                ]])
            )
        
        elif data.startswith("toggle_habit_"):
            habit_id = int(data.split("_")[2])
            status = self.db.toggle_habit_status(habit_id)
            
            # Обновляем отображение привычек
            habits_text = "📋 Ваши привычки:\n\n"
            habits = self.db.get_habits()
            
            for habit in habits:
                current_status = self.db.get_habit_status(habit['id'])
                status_icon = "✅" if current_status == 'completed' else "⏳"
                habits_text += f"{status_icon} {habit['name']} в {habit['time']}\n"
            
            await query.edit_message_text(
                habits_text,
                reply_markup=self.get_habits_keyboard()
            )
        
        elif data.startswith("complete_"):
            habit_id = int(data.split("_")[1])
            self.db.toggle_habit_status(habit_id)
            await query.edit_message_text("✅ Задача отмечена как выполненная!")
        
        elif data.startswith("remind_later_"):
            habit_id = int(data.split("_")[2])
            await query.edit_message_text("⏰ Напомню через 30 минут!")
            # Здесь можно добавить логику напоминания позже
        
        elif data == "stats":
            habits = self.db.get_habits()
            plans = self.db.get_plans()
            
            stats_text = "📊 Ваша статистика:\n\n"
            stats_text += f"📋 Привычек: {len(habits)}\n"
            stats_text += f"📅 Планов: {len(plans)}\n\n"
            
            # Подсчитываем выполненные задачи за сегодня
            completed_today = 0
            for habit in habits:
                if self.db.get_habit_status(habit['id']) == 'completed':
                    completed_today += 1
            
            stats_text += f"✅ Выполнено сегодня: {completed_today}/{len(habits)}\n"
            
            if completed_today == len(habits) and len(habits) > 0:
                stats_text += "\n🎉 Отлично! Все задачи выполнены!"
            elif completed_today > 0:
                stats_text += f"\n💪 Продолжайте в том же духе! Осталось {len(habits) - completed_today} задач."
            
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]]
            await query.edit_message_text(stats_text, reply_markup=InlineKeyboardMarkup(keyboard))
        
        elif data == "settings":
            settings_text = "⚙️ Настройки:\n\n"
            settings_text += "🕐 Время пробуждения: 04:10\n"
            settings_text += "🔔 Уведомления: Включены\n"
            settings_text += "📱 Язык: Русский\n\n"
            settings_text += "Выберите настройку для изменения:"
            
            keyboard = [
                [InlineKeyboardButton("🕐 Изменить время пробуждения", callback_data="change_wake_time")],
                [InlineKeyboardButton("🔔 Настройки уведомлений", callback_data="notification_settings")],
                [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
            ]
            await query.edit_message_text(settings_text, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def message_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        message_text = update.message.text
        user_id = update.effective_user.id
        
        # Проверяем, создается ли план
        if 'plan_name' not in context.user_data:
            context.user_data['plan_name'] = message_text
            
            # Создаем план
            plan_id = self.db.add_plan(
                name=message_text,
                description="",
                scheduled_time=context.user_data.get('plan_time', '12:00'),
                repeat_type=context.user_data.get('plan_repeat_type', 'once')
            )
            
            # Очищаем временные данные
            context.user_data.pop('plan_name', None)
            context.user_data.pop('plan_time', None)
            context.user_data.pop('plan_repeat_type', None)
            
            await update.message.reply_text(
                f"✅ План '{message_text}' успешно создан!",
                reply_markup=self.get_main_menu_keyboard()
            )
            return
        
        # Обычная обработка сообщений
        message_text_lower = message_text.lower()
        
        if "привет" in message_text_lower or "hello" in message_text_lower:
            await update.message.reply_text("Привет! Как дела? Чем могу помочь?")
        elif "спасибо" in message_text_lower or "thanks" in message_text_lower:
            await update.message.reply_text("Пожалуйста! Рад помочь! 😊")
        elif "статистика" in message_text_lower or "stats" in message_text_lower:
            await self.show_stats(update, context)
        else:
            await update.message.reply_text(
                "Используйте меню для навигации или команду /start для начала работы!"
            )
    
    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать статистику"""
        habits = self.db.get_habits()
        plans = self.db.get_plans()
        
        stats_text = "📊 Ваша статистика:\n\n"
        stats_text += f"📋 Привычек: {len(habits)}\n"
        stats_text += f"📅 Планов: {len(plans)}\n\n"
        
        # Подсчитываем выполненные задачи за сегодня
        completed_today = 0
        for habit in habits:
            if self.db.get_habit_status(habit['id']) == 'completed':
                completed_today += 1
        
        stats_text += f"✅ Выполнено сегодня: {completed_today}/{len(habits)}\n"
        
        if completed_today == len(habits) and len(habits) > 0:
            stats_text += "\n🎉 Отлично! Все задачи выполнены!"
        elif completed_today > 0:
            stats_text += f"\n💪 Продолжайте в том же духе! Осталось {len(habits) - completed_today} задач."
        
        await update.message.reply_text(stats_text)
    
    def run(self):
        """Запустить бота"""
        # Создаем приложение
        self.application = Application.builder().token(BOT_TOKEN).build()
        
        # Добавляем обработчики
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("ai", self.ai_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.message_handler))
        
        # Инициализируем планировщик
        self.scheduler = HabitScheduler(self.application.bot, self.db)
        
        # Запускаем планировщик
        self.scheduler.start()
        
        # Запускаем бота
        logger.info("Бот запущен!")
        self.application.run_polling()

if __name__ == "__main__":
    bot = HabitBot()
    bot.run()