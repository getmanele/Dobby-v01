from datetime import datetime, timedelta
from typing import Dict, List, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

class TaskCreator:
    """Класс для создания новых задач через диалог"""
    
    # Состояния диалога
    WAITING_TITLE, WAITING_TIME, WAITING_REPEAT, WAITING_DESCRIPTION = range(4)
    
    def __init__(self, db, emojis):
        self.db = db
        self.emojis = emojis
    
    async def start_simple_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать создание простой задачи"""
        query = update.callback_query
        await query.answer()
        
        text = "📝 **Создание простой задачи**\n\nВведите название задачи:"
        
        keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
        context.user_data['task_type'] = 'simple'
        return self.WAITING_TITLE
    
    async def start_timed_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать создание задачи с временем"""
        query = update.callback_query
        await query.answer()
        
        text = "⏰ **Создание задачи с временем**\n\nВведите название задачи:"
        
        keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
        context.user_data['task_type'] = 'timed'
        return self.WAITING_TITLE
    
    async def start_recurring_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начать создание повторяющейся задачи"""
        query = update.callback_query
        await query.answer()
        
        text = "🔄 **Создание повторяющейся задачи**\n\nВведите название задачи:"
        
        keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]]
        
        await query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        
        context.user_data['task_type'] = 'recurring'
        return self.WAITING_TITLE
    
    async def receive_title(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получить название задачи"""
        title = update.message.text.strip()
        
        if len(title) < 2:
            await update.message.reply_text("Название слишком короткое. Попробуйте еще раз:")
            return self.WAITING_TITLE
        
        context.user_data['task_title'] = title
        task_type = context.user_data.get('task_type', 'simple')
        
        if task_type == 'simple':
            # Для простой задачи сразу создаем
            await self.create_simple_task(update, context)
            return ConversationHandler.END
        
        elif task_type in ['timed', 'recurring']:
            # Запрашиваем время
            text = f"⏰ Введите время для задачи '{title}'\n\n"
            text += "Формат: ЧЧ:ММ (например: 07:30, 14:15)\n"
            text += "Или выберите из предложенных:"
            
            # Предлагаем популярные времена
            keyboard = [
                [
                    InlineKeyboardButton("🌅 06:00", callback_data="time_06:00"),
                    InlineKeyboardButton("🌅 07:00", callback_data="time_07:00"),
                    InlineKeyboardButton("🌅 08:00", callback_data="time_08:00")
                ],
                [
                    InlineKeyboardButton("🌞 12:00", callback_data="time_12:00"),
                    InlineKeyboardButton("🌞 13:00", callback_data="time_13:00"),
                    InlineKeyboardButton("🌞 14:00", callback_data="time_14:00")
                ],
                [
                    InlineKeyboardButton("🌆 18:00", callback_data="time_18:00"),
                    InlineKeyboardButton("🌆 19:00", callback_data="time_19:00"),
                    InlineKeyboardButton("🌆 20:00", callback_data="time_20:00")
                ],
                [InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]
            ]
            
            await update.message.reply_text(
                text, 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            
            return self.WAITING_TIME
    
    async def receive_time(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получить время для задачи"""
        if update.callback_query:
            # Время выбрано из кнопок
            query = update.callback_query
            await query.answer()
            
            if query.data.startswith("time_"):
                time_str = query.data.split("_")[1]
                context.user_data['task_time'] = time_str
                
                task_type = context.user_data.get('task_type')
                
                if task_type == 'timed':
                    await self.create_timed_task(update, context)
                    return ConversationHandler.END
                elif task_type == 'recurring':
                    await self.ask_repeat_type(update, context)
                    return self.WAITING_REPEAT
        else:
            # Время введено текстом
            time_text = update.message.text.strip()
            
            # Проверяем формат времени
            try:
                datetime.strptime(time_text, '%H:%M')
                context.user_data['task_time'] = time_text
                
                task_type = context.user_data.get('task_type')
                
                if task_type == 'timed':
                    await self.create_timed_task(update, context)
                    return ConversationHandler.END
                elif task_type == 'recurring':
                    await self.ask_repeat_type(update, context)
                    return self.WAITING_REPEAT
                    
            except ValueError:
                await update.message.reply_text(
                    "❌ Неверный формат времени. Используйте ЧЧ:ММ (например: 07:30)"
                )
                return self.WAITING_TIME
    
    async def ask_repeat_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Спросить тип повтора для повторяющейся задачи"""
        title = context.user_data.get('task_title')
        time_str = context.user_data.get('task_time')
        
        text = f"🔄 **Настройка повтора**\n\n"
        text += f"Задача: {title}\n"
        text += f"Время: {time_str}\n\n"
        text += "Как часто повторять?"
        
        keyboard = [
            [InlineKeyboardButton("📅 Каждый день", callback_data="repeat_daily")],
            [InlineKeyboardButton("📅 Раз в неделю", callback_data="repeat_weekly")],
            [InlineKeyboardButton("📅 Раз в месяц", callback_data="repeat_monthly")],
            [InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]
        ]
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text, 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                text, 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
    
    async def receive_repeat_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получить тип повтора"""
        query = update.callback_query
        await query.answer()
        
        repeat_map = {
            'repeat_daily': 'daily',
            'repeat_weekly': 'weekly', 
            'repeat_monthly': 'monthly'
        }
        
        repeat_type = repeat_map.get(query.data)
        if repeat_type:
            context.user_data['task_repeat'] = repeat_type
            await self.create_recurring_task(update, context)
        
        return ConversationHandler.END
    
    async def create_simple_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Создать простую задачу"""
        user_id = update.effective_user.id
        title = context.user_data.get('task_title')
        
        task_id = self.db.add_task(
            user_id=user_id,
            title=title,
            description="",
            scheduled_time=None,
            repeat_type="once"
        )
        
        text = f"✅ **Задача создана!**\n\n"
        text += f"📝 {title}\n"
        text += f"🆔 ID: {task_id}"
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои задачи", callback_data="show_tasks")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        await update.message.reply_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def create_timed_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Создать задачу с временем"""
        user_id = update.effective_user.id
        title = context.user_data.get('task_title')
        time_str = context.user_data.get('task_time')
        
        task_id = self.db.add_task(
            user_id=user_id,
            title=title,
            description="",
            scheduled_time=time_str,
            repeat_type="once"
        )
        
        text = f"✅ **Задача с временем создана!**\n\n"
        text += f"📝 {title}\n"
        text += f"⏰ Время: {time_str}\n"
        text += f"🆔 ID: {task_id}\n\n"
        text += "Я напомню вам об этой задаче в указанное время!"
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои задачи", callback_data="show_tasks")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text, 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                text, 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
    
    async def create_recurring_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Создать повторяющуюся задачу"""
        user_id = update.effective_user.id
        title = context.user_data.get('task_title')
        time_str = context.user_data.get('task_time')
        repeat_type = context.user_data.get('task_repeat')
        
        task_id = self.db.add_task(
            user_id=user_id,
            title=title,
            description="",
            scheduled_time=time_str,
            repeat_type=repeat_type
        )
        
        repeat_text = {
            'daily': 'каждый день',
            'weekly': 'раз в неделю',
            'monthly': 'раз в месяц'
        }.get(repeat_type, 'неизвестно')
        
        text = f"✅ **Повторяющаяся задача создана!**\n\n"
        text += f"📝 {title}\n"
        text += f"⏰ Время: {time_str}\n"
        text += f"🔄 Повтор: {repeat_text}\n"
        text += f"🆔 ID: {task_id}\n\n"
        text += f"Я буду напоминать вам об этой задаче {repeat_text} в {time_str}!"
        
        keyboard = [
            [InlineKeyboardButton("📋 Мои задачи", callback_data="show_tasks")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")]
        ]
        
        await update.callback_query.edit_message_text(
            text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Отменить создание задачи"""
        await update.message.reply_text("Создание задачи отменено.")
        return ConversationHandler.END