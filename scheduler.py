import asyncio
import schedule
import time
import threading
from datetime import datetime, timedelta
from database import DatabaseManager
from config import DATABASE_PATH
import logging

logger = logging.getLogger(__name__)

class ReminderScheduler:
    def __init__(self, bot_application):
        self.db = DatabaseManager(DATABASE_PATH)
        self.bot_app = bot_application
        self.running = False
        self.scheduler_thread = None
    
    def start(self):
        """Запуск планировщика"""
        self.running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        logger.info("Планировщик напоминаний запущен")
    
    def stop(self):
        """Остановка планировщика"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join()
        logger.info("Планировщик напоминаний остановлен")
    
    def _run_scheduler(self):
        """Основной цикл планировщика"""
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(30)  # Проверяем каждые 30 секунд
            except Exception as e:
                logger.error(f"Ошибка в планировщике: {e}")
                time.sleep(60)
    
    def setup_user_reminders(self, user_id: int):
        """Настройка напоминаний для конкретного пользователя"""
        user = self.db.get_user(user_id)
        if not user:
            return
        
        # Очищаем старые задачи для этого пользователя
        self._clear_user_jobs(user_id)
        
        # Настройка утреннего напоминания
        wake_time = user.get('wake_up_time', '04:10')
        reminder_time = user.get('reminder_time', '04:20')
        
        # Утреннее напоминание
        schedule.every().day.at(reminder_time).do(
            self._send_morning_reminder, user_id
        ).tag(f"user_{user_id}", "morning")
        
        # Настройка напоминаний для планов
        self._setup_plan_reminders(user_id)
        
        logger.info(f"Напоминания настроены для пользователя {user_id}")
    
    def _clear_user_jobs(self, user_id: int):
        """Очистка задач пользователя"""
        schedule.clear(f"user_{user_id}")
    
    def _setup_plan_reminders(self, user_id: int):
        """Настройка напоминаний для планов пользователя"""
        plans = self.db.get_plans(user_id, active_only=True)
        
        for plan in plans:
            if plan['time'] and not plan['is_completed']:
                # Проверяем частоту выполнения
                if self._should_remind_today(plan):
                    schedule.every().day.at(plan['time']).do(
                        self._send_plan_reminder, user_id, plan['id'], plan['name']
                    ).tag(f"user_{user_id}", f"plan_{plan['id']}")
    
    def _should_remind_today(self, plan):
        """Проверка, нужно ли напоминать о плане сегодня"""
        frequency = plan['frequency']
        created_at = datetime.fromisoformat(plan['created_at'])
        today = datetime.now().date()
        
        if frequency == 'daily':
            return True
        elif frequency == 'weekly':
            # Напоминаем раз в неделю с дня создания
            days_since_creation = (today - created_at.date()).days
            return days_since_creation % 7 == 0
        elif frequency == 'monthly':
            # Напоминаем раз в месяц с дня создания
            days_since_creation = (today - created_at.date()).days
            return days_since_creation % 30 == 0
        
        return False
    
    async def _send_morning_reminder(self, user_id: int):
        """Отправка утреннего напоминания"""
        try:
            # Получаем планы на сегодня
            today_plans = self.db.get_today_plans(user_id)
            morning_plans = [p for p in today_plans if not p['time'] or p['time'] <= '12:00']
            
            message = "🌅 Доброе утро! Время начинать день!\n\n"
            
            if morning_plans:
                message += "📋 Твои утренние дела:\n"
                for i, plan in enumerate(morning_plans, 1):
                    status = "✅" if plan['is_completed'] else "⏰"
                    time_str = f" в {plan['time']}" if plan['time'] else ""
                    message += f"{i}. {status} {plan['name']}{time_str}\n"
            else:
                message += "🎯 У тебя нет запланированных дел на утро.\n"
                message += "Отличное время для спонтанных дел!"
            
            message += "\n💪 Удачи в новом дне!"
            
            await self._send_message(user_id, message)
            
        except Exception as e:
            logger.error(f"Ошибка отправки утреннего напоминания: {e}")
    
    async def _send_plan_reminder(self, user_id: int, plan_id: int, plan_name: str):
        """Отправка напоминания о плане"""
        try:
            message = f"⏰ Напоминание!\n\n🎯 Время выполнить: {plan_name}\n\n"
            message += "Нажми /menu чтобы отметить выполнение"
            
            await self._send_message(user_id, message)
            
        except Exception as e:
            logger.error(f"Ошибка отправки напоминания о плане: {e}")
    
    async def _send_message(self, user_id: int, message: str):
        """Отправка сообщения пользователю"""
        try:
            await self.bot_app.bot.send_message(
                chat_id=user_id,
                text=message
            )
        except Exception as e:
            logger.error(f"Ошибка отправки сообщения пользователю {user_id}: {e}")
    
    def refresh_user_reminders(self, user_id: int):
        """Обновление напоминаний пользователя"""
        self.setup_user_reminders(user_id)
    
    def get_scheduled_jobs(self, user_id: int = None):
        """Получение запланированных задач"""
        if user_id:
            return [job for job in schedule.jobs if f"user_{user_id}" in job.tags]
        return schedule.jobs