import asyncio
import schedule
import time
from datetime import datetime, time as dt_time
import logging

logger = logging.getLogger(__name__)

class ReminderScheduler:
    def __init__(self, bot_instance):
        from database import DatabaseManager
        from config import DATABASE_PATH
        self.db = DatabaseManager(DATABASE_PATH)
        self.bot = bot_instance
        self.running = False
    
    async def send_reminder(self, user_id: int, message: str):
        """Отправить напоминание пользователю"""
        try:
            await self.bot.application.bot.send_message(
                chat_id=user_id,
                text=f"⏰ **Напоминание:**\n\n{message}",
                parse_mode='Markdown'
            )
            logger.info(f"Напоминание отправлено пользователю {user_id}")
        except Exception as e:
            logger.error(f"Ошибка отправки напоминания пользователю {user_id}: {e}")
    
    async def check_daily_reminders(self):
        """Проверить ежедневные напоминания"""
        logger.info("Проверка ежедневных напоминаний...")
        
        try:
            # Получаем всех пользователей
            users = self.db.get_all_users()
            
            for user in users:
                user_id = user['user_id']
                plans = self.db.get_today_plans(user_id)
                
                if plans:
                    # Отправляем утреннее напоминание
                    message = "🌅 **Доброе утро!**\n\nВаши планы на сегодня:\n\n"
                    
                    for plan in plans:
                        status = "✅" if plan['is_completed'] else "⏰"
                        time_str = f" в {plan['time']}" if plan['time'] else ""
                        message += f"{status} {plan['title']}{time_str}\n"
                    
                    message += "\nУдачного дня! 💪"
                    
                    await self.send_reminder(user_id, message)
                    
        except Exception as e:
            logger.error(f"Ошибка при проверке ежедневных напоминаний: {e}")
    
    async def check_time_based_reminders(self):
        """Проверить напоминания по времени"""
        current_time = datetime.now().strftime("%H:%M")
        logger.info(f"Проверка напоминаний на {current_time}")
        
        try:
            # Получаем всех пользователей
            users = self.db.get_all_users()
            
            for user in users:
                user_id = user['user_id']
                plans = self.db.get_today_plans(user_id)
                
                # Проверяем, есть ли планы на текущее время
                current_plans = [plan for plan in plans if plan['time'] == current_time]
                
                for plan in current_plans:
                    if not plan['is_completed']:
                        message = f"🕐 **{plan['title']}**"
                        if plan['description']:
                            message += f"\n_{plan['description']}_"
                        
                        await self.send_reminder(user_id, message)
                        
        except Exception as e:
            logger.error(f"Ошибка при проверке напоминаний по времени: {e}")
    
    def schedule_reminders(self):
        """Настроить расписание напоминаний"""
        # Проверка каждую минуту
        schedule.every().minute.do(lambda: asyncio.create_task(self.check_time_based_reminders()))
        
        # Ежедневная проверка в 00:01
        schedule.every().day.at("00:01").do(lambda: asyncio.create_task(self.check_daily_reminders()))
        
        logger.info("Расписание напоминаний настроено")
    
    async def run_scheduler(self):
        """Запустить планировщик"""
        self.running = True
        self.schedule_reminders()
        
        logger.info("Планировщик напоминаний запущен")
        
        while self.running:
            schedule.run_pending()
            await asyncio.sleep(1)
    
    def stop_scheduler(self):
        """Остановить планировщик"""
        self.running = False
        logger.info("Планировщик напоминаний остановлен")

# Функция для запуска планировщика в отдельном потоке
async def start_scheduler(bot_instance):
    """Запустить планировщик в фоновом режиме"""
    scheduler = ReminderScheduler(bot_instance)
    await scheduler.run_scheduler()