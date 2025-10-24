import asyncio
import schedule
import time
from datetime import datetime, time as dt_time
from typing import Callable
import logging

class HabitScheduler:
    def __init__(self, bot_instance, db_manager):
        self.bot = bot_instance
        self.db = db_manager
        self.running = False
        self.logger = logging.getLogger(__name__)
    
    def start(self):
        """Запустить планировщик"""
        self.running = True
        self.logger.info("Планировщик привычек запущен")
        
        # Планируем задачи
        self.schedule_habits()
        
        # Запускаем в отдельном потоке
        asyncio.create_task(self._run_scheduler())
    
    def stop(self):
        """Остановить планировщик"""
        self.running = False
        self.logger.info("Планировщик привычек остановлен")
    
    def schedule_habits(self):
        """Запланировать все привычки"""
        habits = self.db.get_habits()
        
        for habit in habits:
            if habit['enabled']:
                self._schedule_habit(habit)
    
    def _schedule_habit(self, habit):
        """Запланировать конкретную привычку"""
        habit_time = habit['time']
        habit_id = habit['id']
        habit_name = habit['name']
        
        # Планируем на каждый день
        schedule.every().day.at(habit_time).do(
            self._send_reminder,
            habit_id=habit_id,
            habit_name=habit_name
        )
        
        self.logger.info(f"Запланирована привычка '{habit_name}' на {habit_time}")
    
    async def _send_reminder(self, habit_id: int, habit_name: str):
        """Отправить напоминание о привычке"""
        try:
            # Получаем всех пользователей (в данном случае один пользователь)
            # В реальном приложении здесь будет логика получения списка пользователей
            user_id = 1  # Заглушка для одного пользователя
            
            # Проверяем, не была ли уже выполнена сегодня
            status = self.db.get_habit_status(habit_id)
            
            if status == 'not_completed':
                message = f"⏰ Напоминание: {habit_name}\n\nНажмите на кнопку, когда выполните задачу!"
                
                # Создаем клавиатуру с кнопкой для отметки выполнения
                from telegram import InlineKeyboardButton, InlineKeyboardMarkup
                keyboard = [[
                    InlineKeyboardButton("✅ Выполнено", callback_data=f"complete_{habit_id}"),
                    InlineKeyboardButton("⏰ Напомнить позже", callback_data=f"remind_later_{habit_id}")
                ]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await self.bot.send_message(
                    chat_id=user_id,
                    text=message,
                    reply_markup=reply_markup
                )
                
                self.logger.info(f"Отправлено напоминание о привычке: {habit_name}")
        
        except Exception as e:
            self.logger.error(f"Ошибка при отправке напоминания: {e}")
    
    async def _run_scheduler(self):
        """Запустить основной цикл планировщика"""
        while self.running:
            schedule.run_pending()
            await asyncio.sleep(1)
    
    def reschedule_habits(self):
        """Перепланировать все привычки (при изменении расписания)"""
        schedule.clear()
        self.schedule_habits()
        self.logger.info("Привычки перепланированы")