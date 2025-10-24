#!/usr/bin/env python3
"""
ИИ-помощник для управления делами и привычками
Telegram бот с системой напоминаний и изучением паттернов пользователя
"""

import asyncio
import logging
import signal
import sys
from telegram_bot import HabitsBot
from scheduler import start_scheduler
from ai_learning import AILearningSystem
from database import DatabaseManager
from config import DATABASE_PATH

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('habits_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class HabitsAssistant:
    def __init__(self):
        self.bot = None
        self.scheduler_task = None
        self.running = False
        
    async def start(self):
        """Запуск ИИ-помощника"""
        logger.info("Запуск ИИ-помощника для управления делами...")
        
        try:
            # Инициализация базы данных
            db = DatabaseManager(DATABASE_PATH)
            logger.info("База данных инициализирована")
            
            # Инициализация ИИ системы обучения
            ai_system = AILearningSystem(db)
            logger.info("ИИ система обучения инициализирована")
            
            # Создание и запуск бота
            self.bot = HabitsBot()
            logger.info("Telegram бот инициализирован")
            
            # Запуск планировщика напоминаний в фоновом режиме
            self.scheduler_task = asyncio.create_task(start_scheduler(self.bot))
            logger.info("Планировщик напоминаний запущен")
            
            self.running = True
            
            # Запуск бота
            await self.bot.application.initialize()
            await self.bot.application.start()
            await self.bot.application.updater.start_polling()
            
            logger.info("ИИ-помощник успешно запущен!")
            logger.info("Бот готов к работе. Нажмите Ctrl+C для остановки.")
            
            # Ожидание сигнала остановки
            await self.wait_for_shutdown()
            
        except Exception as e:
            logger.error(f"Ошибка при запуске: {e}")
            await self.shutdown()
    
    async def wait_for_shutdown(self):
        """Ожидание сигнала остановки"""
        def signal_handler(signum, frame):
            logger.info(f"Получен сигнал {signum}, начинаем остановку...")
            asyncio.create_task(self.shutdown())
        
        # Регистрация обработчиков сигналов
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Ожидание завершения
        try:
            while self.running:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Получен сигнал прерывания")
            await self.shutdown()
    
    async def shutdown(self):
        """Остановка ИИ-помощника"""
        if not self.running:
            return
            
        logger.info("Остановка ИИ-помощника...")
        self.running = False
        
        try:
            # Остановка планировщика
            if self.scheduler_task:
                self.scheduler_task.cancel()
                try:
                    await self.scheduler_task
                except asyncio.CancelledError:
                    pass
                logger.info("Планировщик остановлен")
            
            # Остановка бота
            if self.bot:
                await self.bot.application.updater.stop()
                await self.bot.application.stop()
                await self.bot.application.shutdown()
                logger.info("Telegram бот остановлен")
            
            logger.info("ИИ-помощник успешно остановлен")
            
        except Exception as e:
            logger.error(f"Ошибка при остановке: {e}")
        finally:
            sys.exit(0)

def main():
    """Главная функция"""
    print("🤖 ИИ-помощник для управления делами и привычками")
    print("=" * 50)
    print("Функции:")
    print("• Автоматические напоминания по времени")
    print("• Создание планов с различными типами повторения")
    print("• Отслеживание выполнения задач")
    print("• ИИ-анализ ваших привычек и паттернов")
    print("• Персонализированные рекомендации")
    print("=" * 50)
    
    # Создание и запуск помощника
    assistant = HabitsAssistant()
    
    try:
        asyncio.run(assistant.start())
    except KeyboardInterrupt:
        logger.info("Программа прервана пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()