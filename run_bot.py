#!/usr/bin/env python3
"""
Скрипт для запуска ИИ-помощника для управления делами
"""

import asyncio
import logging
import sys
from bot import HabitBot

def setup_logging():
    """Настройка логирования"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('bot.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def main():
    """Главная функция"""
    print("🤖 Запуск ИИ-помощника для управления делами...")
    
    # Настройка логирования
    setup_logging()
    
    try:
        # Создаем и запускаем бота
        bot = HabitBot()
        bot.run()
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        logging.error(f"Ошибка при запуске бота: {e}")

if __name__ == "__main__":
    main()