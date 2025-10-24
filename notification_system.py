import schedule
import time
import threading
import asyncio
from datetime import datetime, timedelta
import pytz
from typing import Dict, List
import logging

from database import DatabaseManager
from config import DATABASE_PATH, TIMEZONE

logger = logging.getLogger(__name__)

class NotificationSystem:
    def __init__(self, bot_instance):
        self.bot = bot_instance
        self.db = DatabaseManager(DATABASE_PATH)
        self.moscow_tz = pytz.timezone('Europe/Moscow')
        self.running = False
        
    def start(self):
        """Запуск системы уведомлений"""
        self.running = True
        self.setup_schedules()
        
        # Запускаем в отдельном потоке
        notification_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        notification_thread.start()
        logger.info("Система уведомлений запущена")
    
    def stop(self):
        """Остановка системы уведомлений"""
        self.running = False
        schedule.clear()
        logger.info("Система уведомлений остановлена")
    
    def _run_scheduler(self):
        """Основной цикл планировщика"""
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(30)  # Проверяем каждые 30 секунд
            except Exception as e:
                logger.error(f"Ошибка в планировщике: {e}")
                time.sleep(60)
    
    def setup_schedules(self):
        """Настройка расписания уведомлений"""
        # Очищаем предыдущие задачи
        schedule.clear()
        
        # Настраиваем уведомления для каждого пользователя
        self._setup_user_notifications()
        
        # Настраиваем ежедневные напоминания
        schedule.every().day.at("04:20").do(self._send_morning_reminder)
        schedule.every().day.at("17:00").do(self._send_evening_reminder)
        schedule.every().day.at("18:00").do(self._send_polish_lesson_reminder)
    
    def _setup_user_notifications(self):
        """Настройка персональных уведомлений для каждого пользователя"""
        # Получаем всех пользователей и их привычки
        # В реальном приложении лучше использовать более эффективный способ
        
        # Для демонстрации создаем уведомления для основных времен
        times_to_check = ["04:20", "17:00", "18:00"]
        
        for time_str in times_to_check:
            schedule.every().day.at(time_str).do(
                self._send_time_based_notifications, 
                time_str
            )
    
    def _send_time_based_notifications(self, time_str: str):
        """Отправка уведомлений по времени"""
        try:
            # Получаем всех пользователей с привычками в это время
            # В реальном приложении здесь будет запрос к БД
            logger.info(f"Проверка уведомлений для времени {time_str}")
            
            # Здесь можно добавить логику отправки уведомлений
            # через Telegram Bot API
            
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомлений: {e}")
    
    def _send_morning_reminder(self):
        """Утреннее напоминание"""
        try:
            current_time = datetime.now(self.moscow_tz)
            logger.info(f"Отправка утреннего напоминания в {current_time.strftime('%H:%M')}")
            
            # Здесь будет логика отправки уведомления через бота
            # await self.bot.send_message_to_all_users("🌅 Доброе утро! Время для утренних дел!")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке утреннего напоминания: {e}")
    
    def _send_evening_reminder(self):
        """Вечернее напоминание об отжиманиях"""
        try:
            current_time = datetime.now(self.moscow_tz)
            logger.info(f"Отправка напоминания об отжиманиях в {current_time.strftime('%H:%M')}")
            
            # Здесь будет логика отправки уведомления через бота
            # await self.bot.send_message_to_all_users("💪 Время для отжиманий! 50 раз!")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке напоминания об отжиманиях: {e}")
    
    def _send_polish_lesson_reminder(self):
        """Напоминание об уроке польского"""
        try:
            current_time = datetime.now(self.moscow_tz)
            logger.info(f"Отправка напоминания об уроке польского в {current_time.strftime('%H:%M')}")
            
            # Здесь будет логика отправки уведомления через бота
            # await self.bot.send_message_to_all_users("🇵🇱 Время для урока польского! 10 минут!")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке напоминания об уроке польского: {e}")
    
    def add_user_notification(self, user_id: int, habit_name: str, time_str: str):
        """Добавить персональное уведомление для пользователя"""
        try:
            # Создаем уникальное имя задачи
            job_name = f"user_{user_id}_{habit_name}_{time_str}"
            
            # Удаляем предыдущую задачу, если она есть
            for job in schedule.jobs:
                if hasattr(job, 'name') and job.name == job_name:
                    schedule.cancel_job(job)
            
            # Добавляем новую задачу
            job = schedule.every().day.at(time_str).do(
                self._send_user_notification, 
                user_id, 
                habit_name
            )
            job.name = job_name
            
            logger.info(f"Добавлено уведомление для пользователя {user_id}: {habit_name} в {time_str}")
            
        except Exception as e:
            logger.error(f"Ошибка при добавлении уведомления: {e}")
    
    def _send_user_notification(self, user_id: int, habit_name: str):
        """Отправка персонального уведомления"""
        try:
            logger.info(f"Отправка уведомления пользователю {user_id} о привычке {habit_name}")
            
            # Здесь будет логика отправки уведомления через бота
            # await self.bot.send_message_to_user(user_id, f"⏰ Напоминание: {habit_name}")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке персонального уведомления: {e}")
    
    def remove_user_notification(self, user_id: int, habit_name: str, time_str: str):
        """Удалить персональное уведомление"""
        try:
            job_name = f"user_{user_id}_{habit_name}_{time_str}"
            
            for job in schedule.jobs:
                if hasattr(job, 'name') and job.name == job_name:
                    schedule.cancel_job(job)
                    logger.info(f"Удалено уведомление для пользователя {user_id}: {habit_name} в {time_str}")
                    break
                    
        except Exception as e:
            logger.error(f"Ошибка при удалении уведомления: {e}")
    
    def get_scheduled_notifications(self) -> List[Dict]:
        """Получить список запланированных уведомлений"""
        notifications = []
        
        for job in schedule.jobs:
            if hasattr(job, 'name') and job.name.startswith('user_'):
                # Парсим имя задачи
                parts = job.name.split('_')
                if len(parts) >= 4:
                    user_id = int(parts[1])
                    habit_name = '_'.join(parts[2:-1])
                    time_str = parts[-1]
                    
                    notifications.append({
                        'user_id': user_id,
                        'habit_name': habit_name,
                        'time': time_str,
                        'next_run': job.next_run
                    })
        
        return notifications