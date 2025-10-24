import logging
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from datetime import datetime, time, date
import asyncio
from database import DatabaseManager
from config import BOT_TOKEN, DATABASE_PATH
import json

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class HabitsBot:
    def __init__(self):
        self.db = DatabaseManager(DATABASE_PATH)
        self.application = Application.builder().token(BOT_TOKEN).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        """Настройка обработчиков команд"""
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("plans", self.show_plans_command))
        self.application.add_handler(CommandHandler("today", self.show_today_command))
        self.application.add_handler(CommandHandler("add_plan", self.add_plan_command))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user = update.effective_user
        self.db.add_user(user.id, user.username)
        
        welcome_text = f"""
🤖 Привет, {user.first_name}! 

Я твой ИИ-помощник для управления делами и привычками. Я буду:
• Напоминать тебе о важных задачах
• Отслеживать твои привычки
• Помогать планировать день
• Изучать твои паттерны поведения

Используй /help чтобы увидеть все команды.
        """
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои планы", callback_data="show_plans")],
            [InlineKeyboardButton("📅 Сегодня", callback_data="show_today")],
            [InlineKeyboardButton("➕ Добавить план", callback_data="add_plan")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_text, reply_markup=reply_markup)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_text = """
🤖 **Доступные команды:**

/start - Запустить бота
/help - Показать эту справку
/plans - Показать все планы
/today - Показать планы на сегодня
/add_plan - Добавить новый план

**Основные функции:**
• Автоматические напоминания по времени
• Создание планов с повторением (ежедневно, еженедельно, ежемесячно)
• Отметка выполнения задач
• Изучение ваших привычек и паттернов

**Примеры использования:**
• "Напомни мне в 17:00 отжаться 50 раз"
• "Каждый день в 18:00 урок польского 10 минут"
• "Каждую неделю в понедельник уборка"
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def show_plans_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать все планы пользователя"""
        await self.show_plans(update, context)
    
    async def show_today_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать планы на сегодня"""
        await self.show_today_plans(update, context)
    
    async def add_plan_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Добавить новый план"""
        await self.show_add_plan_menu(update, context)
    
    async def show_plans(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать все планы пользователя"""
        user_id = update.effective_user.id
        plans = self.db.get_user_plans(user_id)
        
        if not plans:
            text = "📋 У вас пока нет планов.\n\nИспользуйте /add_plan чтобы добавить первый план!"
            keyboard = [[InlineKeyboardButton("➕ Добавить план", callback_data="add_plan")]]
        else:
            text = "📋 **Ваши планы:**\n\n"
            keyboard = []
            
            for plan in plans:
                status = "✅" if plan['is_active'] else "❌"
                time_str = f" в {plan['time']}" if plan['time'] else ""
                repeat_str = self.get_repeat_text(plan['repeat_type'], plan['repeat_day'])
                
                text += f"{status} **{plan['title']}**{time_str}\n"
                if plan['description']:
                    text += f"   _{plan['description']}_\n"
                text += f"   🔄 {repeat_str}\n\n"
                
                # Кнопка для переключения статуса
                keyboard.append([
                    InlineKeyboardButton(
                        f"{'✅' if plan['is_active'] else '❌'} {plan['title']}", 
                        callback_data=f"toggle_plan_{plan['id']}"
                    )
                ])
            
            keyboard.append([InlineKeyboardButton("➕ Добавить план", callback_data="add_plan")])
            keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="main_menu")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def show_today_plans(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать планы на сегодня"""
        user_id = update.effective_user.id
        plans = self.db.get_today_plans(user_id)
        
        if not plans:
            text = "📅 **Сегодня у вас нет запланированных дел!**\n\nОтличный день для отдыха или добавления новых планов."
            keyboard = [[InlineKeyboardButton("➕ Добавить план", callback_data="add_plan")]]
        else:
            text = f"📅 **Планы на {date.today().strftime('%d.%m.%Y')}:**\n\n"
            keyboard = []
            
            for plan in plans:
                status = "✅" if plan['is_completed'] else "⏰"
                time_str = f" в {plan['time']}" if plan['time'] else ""
                
                text += f"{status} **{plan['title']}**{time_str}\n"
                if plan['description']:
                    text += f"   _{plan['description']}_\n"
                text += "\n"
                
                # Кнопка для отметки выполнения
                button_text = f"{'✅' if plan['is_completed'] else '⏰'} {plan['title']}"
                keyboard.append([
                    InlineKeyboardButton(button_text, callback_data=f"complete_plan_{plan['id']}")
                ])
            
            keyboard.append([InlineKeyboardButton("➕ Добавить план", callback_data="add_plan")])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="main_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def show_add_plan_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню добавления плана"""
        text = """
➕ **Создание нового плана**

Выберите тип повторения:
        """
        
        keyboard = [
            [InlineKeyboardButton("🔄 Каждый день", callback_data="add_plan_daily")],
            [InlineKeyboardButton("📅 Еженедельно", callback_data="add_plan_weekly")],
            [InlineKeyboardButton("📆 Ежемесячно", callback_data="add_plan_monthly")],
            [InlineKeyboardButton("🎯 Один раз", callback_data="add_plan_once")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на кнопки"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data == "main_menu":
            await self.show_main_menu(update, context)
        elif data == "show_plans":
            await self.show_plans(update, context)
        elif data == "show_today":
            await self.show_today_plans(update, context)
        elif data == "add_plan":
            await self.show_add_plan_menu(update, context)
        elif data.startswith("toggle_plan_"):
            plan_id = int(data.split("_")[2])
            await self.toggle_plan_status(update, context, plan_id)
        elif data.startswith("complete_plan_"):
            plan_id = int(data.split("_")[2])
            await self.toggle_plan_completion(update, context, plan_id)
        elif data.startswith("add_plan_"):
            repeat_type = data.split("_")[2]
            await self.start_plan_creation(update, context, repeat_type)
    
    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать главное меню"""
        text = "🤖 **Главное меню**\n\nВыберите действие:"
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои планы", callback_data="show_plans")],
            [InlineKeyboardButton("📅 Сегодня", callback_data="show_today")],
            [InlineKeyboardButton("➕ Добавить план", callback_data="add_plan")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def toggle_plan_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE, plan_id: int):
        """Переключить статус плана (активный/неактивный)"""
        user_id = update.effective_user.id
        
        # Получаем текущий статус плана
        plans = self.db.get_user_plans(user_id, active_only=False)
        plan = next((p for p in plans if p['id'] == plan_id), None)
        
        if plan:
            # Переключаем статус
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE plans SET is_active = NOT is_active WHERE id = ? AND user_id = ?
            ''', (plan_id, user_id))
            conn.commit()
            conn.close()
            
            await update.callback_query.answer("Статус плана изменен!")
        else:
            await update.callback_query.answer("План не найден!")
        
        await self.show_plans(update, context)
    
    async def toggle_plan_completion(self, update: Update, context: ContextTypes.DEFAULT_TYPE, plan_id: int):
        """Переключить статус выполнения плана"""
        user_id = update.effective_user.id
        self.db.toggle_plan_completion(plan_id, user_id)
        
        await update.callback_query.answer("Статус выполнения обновлен!")
        await self.show_today_plans(update, context)
    
    async def start_plan_creation(self, update: Update, context: ContextTypes.DEFAULT_TYPE, repeat_type: str):
        """Начать создание плана"""
        context.user_data['creating_plan'] = True
        context.user_data['plan_repeat_type'] = repeat_type
        
        text = f"""
➕ **Создание плана ({self.get_repeat_text(repeat_type)})**

Введите название плана:
        """
        
        await update.callback_query.edit_message_text(text, parse_mode='Markdown')
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        if context.user_data.get('creating_plan'):
            await self.handle_plan_creation(update, context)
        else:
            await update.message.reply_text("Используйте /help чтобы увидеть доступные команды.")
    
    async def handle_plan_creation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка создания плана"""
        message_text = update.message.text
        user_id = update.effective_user.id
        
        if 'plan_title' not in context.user_data:
            # Сохраняем название плана
            context.user_data['plan_title'] = message_text
            
            text = f"""
✅ Название: **{message_text}**

Теперь введите описание (или отправьте "-" чтобы пропустить):
            """
            await update.message.reply_text(text, parse_mode='Markdown')
            
        elif 'plan_description' not in context.user_data:
            # Сохраняем описание
            description = message_text if message_text != "-" else None
            context.user_data['plan_description'] = description
            
            text = f"""
✅ Название: **{context.user_data['plan_title']}**
✅ Описание: {description or "Не указано"}

Теперь введите время (например, 17:00) или отправьте "-" чтобы пропустить:
            """
            await update.message.reply_text(text, parse_mode='Markdown')
            
        elif 'plan_time' not in context.user_data:
            # Сохраняем время
            time_str = message_text if message_text != "-" else None
            context.user_data['plan_time'] = time_str
            
            # Создаем план
            plan_id = self.db.add_plan(
                user_id=user_id,
                title=context.user_data['plan_title'],
                description=context.user_data['plan_description'],
                time=time_str,
                repeat_type=context.user_data['plan_repeat_type']
            )
            
            text = f"""
🎉 **План успешно создан!**

✅ Название: {context.user_data['plan_title']}
✅ Описание: {context.user_data['plan_description'] or "Не указано"}
✅ Время: {time_str or "Не указано"}
✅ Повторение: {self.get_repeat_text(context.user_data['plan_repeat_type'])}

План добавлен в ваш список!
            """
            
            # Очищаем данные создания плана
            context.user_data.pop('creating_plan', None)
            context.user_data.pop('plan_title', None)
            context.user_data.pop('plan_description', None)
            context.user_data.pop('plan_time', None)
            context.user_data.pop('plan_repeat_type', None)
            
            keyboard = [
                [InlineKeyboardButton("📋 Мои планы", callback_data="show_plans")],
                [InlineKeyboardButton("➕ Добавить еще", callback_data="add_plan")],
                [InlineKeyboardButton("🔙 Главное меню", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    
    def get_repeat_text(self, repeat_type: str, repeat_day: int = None) -> str:
        """Получить текстовое описание типа повторения"""
        if repeat_type == 'daily':
            return "Каждый день"
        elif repeat_type == 'weekly':
            days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
            return f"Каждую неделю ({days[repeat_day-1] if repeat_day else 'день не выбран'})"
        elif repeat_type == 'monthly':
            return f"Каждый месяц ({repeat_day or 'день не выбран'}-го числа)"
        elif repeat_type == 'once':
            return "Один раз"
        return "Неизвестно"
    
    def run(self):
        """Запуск бота"""
        logger.info("Запуск бота...")
        self.application.run_polling()

if __name__ == '__main__':
    bot = HabitsBot()
    bot.run()