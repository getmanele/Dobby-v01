#!/usr/bin/env python3
"""
Запуск ИИ-бота для управления задачами и привычками
"""

import sys
import os

# Добавляем текущую директорию в путь
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from enhanced_bot import EnhancedTaskBot

if __name__ == "__main__":
    print("🚀 Запуск ИИ-помощника для управления делами...")
    print("📱 Telegram: @DobbyRossBot")
    print("⏰ Система напоминаний активна")
    print("🔄 Поддержка повторяющихся задач включена")
    print("📊 Статистика и аналитика готовы")
    print("-" * 50)
    
    try:
        bot = EnhancedTaskBot()
        bot.run()
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка запуска: {e}")
        sys.exit(1)