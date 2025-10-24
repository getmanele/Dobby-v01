import logging
import datetime
import asyncio
from typing import Dict, Any

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, filters, ContextTypes, ConversationHandler
)

from database import HabitsDatabase
from config import TELEGRAM_BOT_TOKEN, MESSAGES, BUTTONS

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
WAITING_PLAN_TITLE, WAITING_PLAN_TIME, WAITING_PLAN_RECURRENCE = range(3)

class HabitsBot:
    def __init__(self):
        self.db = HabitsDatabase()
        self.application = None
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command handler"""
        user = update.effective_user
        self.db.add_user(user.id, user.username, user.first_name)
        
        keyboard = [
            [InlineKeyboardButton(BUTTONS['tasks_today'], callback_data='show_tasks')],
            [InlineKeyboardButton(BUTTONS['create_plan'], callback_data='create_plan')],
            [InlineKeyboardButton(BUTTONS['settings'], callback_data='settings')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"Привет, {user.first_name}! {MESSAGES['welcome']}\n\n{MESSAGES['main_menu']}",
            reply_markup=reply_markup
        )
    
    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show main menu"""
        keyboard = [
            [InlineKeyboardButton(BUTTONS['tasks_today'], callback_data='show_tasks')],
            [InlineKeyboardButton(BUTTONS['create_plan'], callback_data='create_plan')],
            [InlineKeyboardButton(BUTTONS['settings'], callback_data='settings')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                MESSAGES['main_menu'],
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                MESSAGES['main_menu'],
                reply_markup=reply_markup
            )
    
    async def show_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show today's tasks"""
        query = update.callback_query
        await query.answer()
        
        user_id = update.effective_user.id
        tasks = self.db.get_today_tasks(user_id)
        
        if not tasks:
            keyboard = [[InlineKeyboardButton(BUTTONS['back'], callback_data='main_menu')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                "📝 У вас пока нет задач на сегодня.\n\nСоздайте свой первый план!",
                reply_markup=reply_markup
            )
            return
        
        # Create task buttons with status indicators
        keyboard = []
        current_time = datetime.datetime.now().time()
        
        for task in tasks:
            # Determine status icon and highlight current task
            if task['is_completed']:
                status_icon = "✅"
            else:
                status_icon = "⏳"
            
            # Highlight current task based on time
            task_time = None
            if task['time']:
                try:
                    task_time = datetime.time.fromisoformat(task['time'])
                    time_diff = abs((datetime.datetime.combine(datetime.date.today(), current_time) - 
                                   datetime.datetime.combine(datetime.date.today(), task_time)).total_seconds())
                    
                    # Highlight if within 10 minutes
                    if time_diff <= 600:  # 10 minutes
                        status_icon = "🔥" + status_icon
                except:
                    pass
            
            task_text = f"{status_icon} {task['title']}"
            if task['time']:
                task_text += f" ({task['time']})"
            
            keyboard.append([InlineKeyboardButton(
                task_text, 
                callback_data=f"toggle_task_{task['id']}"
            )])
        
        keyboard.append([InlineKeyboardButton(BUTTONS['back'], callback_data='main_menu')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            f"📅 Задачи на сегодня ({datetime.date.today().strftime('%d.%m.%Y')}):",
            reply_markup=reply_markup
        )
    
    async def toggle_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Toggle task completion status"""
        query = update.callback_query
        await query.answer()
        
        # Extract habit_id from callback data
        habit_id = int(query.data.split('_')[-1])
        user_id = update.effective_user.id
        
        # Toggle completion status
        is_completed = self.db.toggle_task_completion(user_id, habit_id)
        
        # Get habit info for feedback
        habit = self.db.get_habit_by_id(habit_id)
        
        if is_completed:
            await query.answer(f"✅ {habit['title']} - выполнено!", show_alert=True)
        else:
            await query.answer(f"⏳ {habit['title']} - отменено", show_alert=True)
        
        # Refresh tasks view
        await self.show_tasks(update, context)
    
    async def start_create_plan(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start creating a new plan"""
        query = update.callback_query
        await query.answer()
        
        keyboard = [[InlineKeyboardButton(BUTTONS['back'], callback_data='main_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "📝 Создание нового плана\n\nВведите название задачи:",
            reply_markup=reply_markup
        )
        
        return WAITING_PLAN_TITLE
    
    async def receive_plan_title(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Receive plan title"""
        context.user_data['plan_title'] = update.message.text
        
        keyboard = [[InlineKeyboardButton(BUTTONS['back'], callback_data='main_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"📝 Название: {update.message.text}\n\n⏰ Введите время напоминания (формат: ЧЧ:ММ, например 07:30) или 'пропустить':",
            reply_markup=reply_markup
        )
        
        return WAITING_PLAN_TIME
    
    async def receive_plan_time(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Receive plan time"""
        time_text = update.message.text.strip().lower()
        
        if time_text == 'пропустить':
            context.user_data['plan_time'] = None
        else:
            try:
                # Validate time format
                datetime.time.fromisoformat(time_text)
                context.user_data['plan_time'] = time_text
            except ValueError:
                await update.message.reply_text(
                    "❌ Неверный формат времени. Используйте ЧЧ:ММ (например, 07:30) или 'пропустить':"
                )
                return WAITING_PLAN_TIME
        
        # Show recurrence options
        keyboard = [
            [InlineKeyboardButton(BUTTONS['daily'], callback_data='recur_daily')],
            [InlineKeyboardButton(BUTTONS['weekly'], callback_data='recur_weekly')],
            [InlineKeyboardButton(BUTTONS['monthly'], callback_data='recur_monthly')],
            [InlineKeyboardButton(BUTTONS['once'], callback_data='recur_once')],
            [InlineKeyboardButton(BUTTONS['back'], callback_data='main_menu')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        time_display = context.user_data['plan_time'] or 'без времени'
        await update.message.reply_text(
            f"📝 Название: {context.user_data['plan_title']}\n⏰ Время: {time_display}\n\n🔄 Выберите периодичность:",
            reply_markup=reply_markup
        )
        
        return WAITING_PLAN_RECURRENCE
    
    async def receive_plan_recurrence(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Receive plan recurrence and save"""
        query = update.callback_query
        await query.answer()
        
        recurrence_map = {
            'recur_daily': 'daily',
            'recur_weekly': 'weekly', 
            'recur_monthly': 'monthly',
            'recur_once': 'once'
        }
        
        recurrence = recurrence_map.get(query.data)
        if not recurrence:
            return ConversationHandler.END
        
        # Save the plan
        user_id = update.effective_user.id
        habit_id = self.db.add_habit(
            user_id=user_id,
            title=context.user_data['plan_title'],
            time=context.user_data['plan_time'],
            recurrence=recurrence
        )
        
        recurrence_text = {
            'daily': 'каждый день',
            'weekly': 'каждую неделю',
            'monthly': 'каждый месяц',
            'once': 'один раз'
        }
        
        keyboard = [[InlineKeyboardButton(BUTTONS['back'], callback_data='main_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        time_display = context.user_data['plan_time'] or 'без времени'
        await query.edit_message_text(
            f"✅ План создан!\n\n📝 {context.user_data['plan_title']}\n⏰ {time_display}\n🔄 {recurrence_text[recurrence]}",
            reply_markup=reply_markup
        )
        
        # Clear user data
        context.user_data.clear()
        
        return ConversationHandler.END
    
    async def cancel_conversation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Cancel conversation"""
        context.user_data.clear()
        await self.show_main_menu(update, context)
        return ConversationHandler.END
    
    async def quick_complete_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Quick complete task from reminder notification"""
        query = update.callback_query
        await query.answer()
        
        # Extract habit_id from callback data
        habit_id = int(query.data.split('_')[-1])
        user_id = update.effective_user.id
        
        # Complete the task
        is_completed = self.db.toggle_task_completion(user_id, habit_id)
        
        # Get habit info for feedback
        habit = self.db.get_habit_by_id(habit_id)
        
        if is_completed:
            await query.edit_message_text(
                f"✅ Отлично! Задача выполнена:\n📝 {habit['title']}\n\n🎉 Так держать!",
                reply_markup=None
            )
        else:
            await query.answer(f"⏳ {habit['title']} - отменено", show_alert=True)
    
    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks"""
        query = update.callback_query
        
        if query.data == 'main_menu':
            await self.show_main_menu(update, context)
        elif query.data == 'show_tasks':
            await self.show_tasks(update, context)
        elif query.data.startswith('toggle_task_'):
            await self.toggle_task(update, context)
        elif query.data.startswith('quick_complete_'):
            await self.quick_complete_task(update, context)
        elif query.data == 'settings':
            await query.answer("⚙️ Настройки пока в разработке", show_alert=True)
    
    def setup_handlers(self):
        """Setup bot handlers"""
        # Conversation handler for creating plans
        create_plan_handler = ConversationHandler(
            entry_points=[CallbackQueryHandler(self.start_create_plan, pattern='^create_plan$')],
            states={
                WAITING_PLAN_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_plan_title)],
                WAITING_PLAN_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_plan_time)],
                WAITING_PLAN_RECURRENCE: [CallbackQueryHandler(self.receive_plan_recurrence, pattern='^recur_')]
            },
            fallbacks=[
                CallbackQueryHandler(self.cancel_conversation, pattern='^main_menu$'),
                CommandHandler('cancel', self.cancel_conversation)
            ]
        )
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(create_plan_handler)
        self.application.add_handler(CallbackQueryHandler(self.button_handler))
    
    async def run(self):
        """Run the bot"""
        self.application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        self.setup_handlers()
        
        logger.info("Starting bot...")
        await self.application.run_polling()

if __name__ == '__main__':
    bot = HabitsBot()
    asyncio.run(bot.run())