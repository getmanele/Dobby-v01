#!/usr/bin/env python3
"""
Personal AI Habits Tracker Telegram Bot
Автоматизация дел и привычек с ИИ-помощником
"""

import asyncio
import logging
import signal
import sys
from threading import Thread

from bot import HabitsBot
from scheduler import TaskScheduler
from config import TELEGRAM_BOT_TOKEN

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('habits_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class HabitsApp:
    def __init__(self):
        self.bot = HabitsBot()
        self.scheduler = TaskScheduler()
        self.running = False
    
    async def start(self):
        """Start the application"""
        logger.info("🤖 Запуск ИИ-помощника для автоматизации дел...")
        
        if not TELEGRAM_BOT_TOKEN:
            logger.error("❌ TELEGRAM_BOT_TOKEN не найден в переменных окружения")
            return
        
        self.running = True
        
        # Start scheduler in separate thread
        logger.info("⏰ Запуск планировщика задач...")
        scheduler_thread = self.scheduler.run_in_thread()
        
        # Setup signal handlers for graceful shutdown
        def signal_handler(signum, frame):
            logger.info("🛑 Получен сигнал завершения...")
            self.stop()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            # Start bot
            logger.info("🚀 Запуск Telegram бота...")
            await self.bot.run()
        except Exception as e:
            logger.error(f"❌ Ошибка при запуске бота: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the application"""
        if self.running:
            logger.info("🛑 Остановка приложения...")
            self.running = False
            self.scheduler.stop_scheduler()
            logger.info("✅ Приложение остановлено")

async def main():
    """Main application entry point"""
    app = HabitsApp()
    
    try:
        await app.start()
    except KeyboardInterrupt:
        logger.info("🛑 Получено прерывание с клавиатуры")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
    finally:
        app.stop()

if __name__ == '__main__':
    print("""
    🤖 ИИ-Помощник для Автоматизации Дел
    =====================================
    
    Функции:
    • ⏰ Напоминания по расписанию
    • 📋 Управление задачами и привычками  
    • ✅ Отслеживание выполнения
    • 🔄 Повторяющиеся планы (ежедневно/еженедельно/ежемесячно)
    • 🔥 Подсветка текущих задач
    
    Telegram Bot: @DobbyRossBot
    
    Для остановки: Ctrl+C
    """)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 До свидания!")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)