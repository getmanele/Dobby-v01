"""
Планировщик задач для отправки напоминаний
"""
import os
import logging
from datetime import datetime, time as dt_time
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot
from telegram.error import TelegramError

from database import TaskDatabase

logger = logging.getLogger(__name__)

# Часовой пояс
TIMEZONE = pytz.timezone(os.getenv('TIMEZONE', 'Europe/Moscow'))


class TaskScheduler:
    def __init__(self, bot_token: str, db: TaskDatabase):
        self.bot = Bot(token=bot_token)
        self.db = db
        self.scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    
    def start(self):
        """Запускает планировщик"""
        # Добавляем задачу на проверку напоминаний каждую минуту
        self.scheduler.add_job(
            self.check_and_send_reminders,
            CronTrigger(second=0, timezone=TIMEZONE),  # Каждую минуту в начале минуты
            id='check_reminders',
            replace_existing=True
        )
        
        self.scheduler.start()
        logger.info("Планировщик задач запущен")
    
    def stop(self):
        """Останавливает планировщик"""
        self.scheduler.shutdown()
        logger.info("Планировщик задач остановлен")
    
    async def check_and_send_reminders(self):
        """Проверяет и отправляет напоминания о задачах"""
        now = datetime.now(TIMEZONE)
        current_time = now.strftime("%H:%M")
        
        logger.info(f"Проверка напоминаний на {current_time}")
        
        # Получаем все задачи на текущее время
        tasks = self.db.get_tasks_by_time(current_time)
        
        for task in tasks:
            user_id = task['user_id']
            task_id = task['id']
            title = task['title']
            description = task.get('description', '')
            repeat_type = task['repeat_type']
            
            # Проверяем, не выполнена ли уже задача сегодня
            is_completed = self.db.is_task_completed_today(task_id)
            
            if is_completed:
                logger.info(f"Задача {task_id} уже выполнена, пропускаем напоминание")
                continue
            
            # Формируем текст напоминания
            message = (
                f"🔔 *Напоминание!*\n\n"
                f"⏰ {current_time}\n"
                f"📝 {title}\n"
            )
            
            if description:
                message += f"\n{description}\n"
            
            message += (
                f"\n💡 Не забудь отметить выполнение в разделе '📋 Мои задачи'"
            )
            
            # Отправляем напоминание
            try:
                await self.bot.send_message(
                    chat_id=user_id,
                    text=message,
                    parse_mode='Markdown'
                )
                logger.info(f"Напоминание отправлено пользователю {user_id} о задаче '{title}'")
            except TelegramError as e:
                logger.error(f"Ошибка при отправке напоминания пользователю {user_id}: {e}")
    
    async def send_morning_summary(self, user_id: int):
        """Отправляет утреннее резюме с задачами на день"""
        tasks = self.db.get_user_tasks(user_id)
        
        if not tasks:
            return
        
        message = "🌅 *Доброе утро!*\n\n📋 Твои задачи на сегодня:\n\n"
        
        for task in tasks:
            time_str = task['time']
            title = task['title']
            message += f"⏰ {time_str} - {title}\n"
        
        message += "\n💪 Отличного дня и продуктивности!"
        
        try:
            await self.bot.send_message(
                chat_id=user_id,
                text=message,
                parse_mode='Markdown'
            )
            logger.info(f"Утреннее резюме отправлено пользователю {user_id}")
        except TelegramError as e:
            logger.error(f"Ошибка при отправке утреннего резюме пользователю {user_id}: {e}")
