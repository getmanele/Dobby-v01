#!/usr/bin/env python3
"""
Персональный ИИ помощник для управления привычками и планами
Telegram бот с системой напоминаний и ИИ памятью
"""

import asyncio
import logging
import signal
import sys
from datetime import datetime
import pytz

from telegram_bot import HabitTrackerBot
from notification_system import NotificationSystem
from config import TELEGRAM_TOKEN, DATABASE_PATH, OPENAI_API_KEY

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('habit_tracker.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class HabitTrackerApp:
    def __init__(self):
        self.bot = None
        self.notification_system = None
        self.running = False
        
    def setup_signal_handlers(self):
        """Настройка обработчиков сигналов для graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Получен сигнал {signum}, завершаем работу...")
            self.shutdown()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def initialize(self):
        """Инициализация приложения"""
        try:
            logger.info("Инициализация приложения...")
            
            # Проверяем конфигурацию
            if not TELEGRAM_TOKEN:
                logger.error("TELEGRAM_TOKEN не настроен!")
                return False
            
            if not OPENAI_API_KEY:
                logger.warning("OPENAI_API_KEY не настроен, ИИ функции будут недоступны")
            
            # Создаем экземпляр бота
            self.bot = HabitTrackerBot()
            
            # Создаем систему уведомлений
            self.notification_system = NotificationSystem(self.bot)
            
            logger.info("Приложение инициализировано успешно")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при инициализации: {e}")
            return False
    
    def start(self):
        """Запуск приложения"""
        try:
            logger.info("Запуск приложения...")
            
            # Настраиваем обработчики сигналов
            self.setup_signal_handlers()
            
            # Инициализируем приложение
            if not self.initialize():
                logger.error("Не удалось инициализировать приложение")
                return False
            
            # Запускаем систему уведомлений
            self.notification_system.start()
            
            # Запускаем Telegram бота
            self.running = True
            self.bot.start_bot()
            
            logger.info("Приложение запущено успешно")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при запуске приложения: {e}")
            return False
    
    def shutdown(self):
        """Остановка приложения"""
        try:
            logger.info("Остановка приложения...")
            
            self.running = False
            
            if self.notification_system:
                self.notification_system.stop()
            
            if self.bot:
                self.bot.stop()
            
            logger.info("Приложение остановлено")
            
        except Exception as e:
            logger.error(f"Ошибка при остановке приложения: {e}")

def main():
    """Главная функция"""
    print("=" * 60)
    print("🤖 Персональный ИИ помощник для управления привычками")
    print("📱 Telegram бот с системой напоминаний")
    print("=" * 60)
    
    # Создаем и запускаем приложение
    app = HabitTrackerApp()
    
    try:
        success = app.start()
        if not success:
            logger.error("Не удалось запустить приложение")
            sys.exit(1)
        
        # Ожидаем завершения
        while app.running:
            try:
                import time
                time.sleep(1)
            except KeyboardInterrupt:
                break
    
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)
    
    finally:
        app.shutdown()

if __name__ == '__main__':
    main()