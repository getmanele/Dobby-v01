#!/usr/bin/env python3
"""
Setup script for Personal AI Habits Tracker
"""

import os
import sys
import subprocess
import sqlite3
from datetime import datetime, time

def install_requirements():
    """Install required packages"""
    print("📦 Установка зависимостей...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Зависимости установлены успешно")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки зависимостей: {e}")
        return False

def setup_database():
    """Initialize database with sample data"""
    print("🗄️ Настройка базы данных...")
    
    from database import HabitsDatabase
    db = HabitsDatabase()
    
    print("✅ База данных инициализирована")
    return True

def create_sample_habits(user_id: int = None):
    """Create sample habits for testing"""
    if not user_id:
        print("ℹ️ Для создания примеров привычек укажите ваш Telegram User ID")
        return
    
    print(f"📝 Создание примеров привычек для пользователя {user_id}...")
    
    from database import HabitsDatabase
    db = HabitsDatabase()
    
    # Add user
    db.add_user(user_id, "test_user", "Test User")
    
    # Sample habits based on user's examples
    sample_habits = [
        {
            "title": "Почистить зубы и умыться",
            "description": "Утренняя гигиена",
            "time": "04:20",  # 20 minutes after wake up at 4:10
            "recurrence": "daily"
        },
        {
            "title": "Отжимания 50 раз",
            "description": "Ежедневная физическая нагрузка",
            "time": "17:00",
            "recurrence": "daily"
        },
        {
            "title": "Урок польского языка",
            "description": "Изучение польского языка 10 минут",
            "time": "18:00",
            "recurrence": "daily"
        },
        {
            "title": "Планирование на завтра",
            "description": "Составление планов на следующий день",
            "time": "21:00",
            "recurrence": "daily"
        }
    ]
    
    for habit in sample_habits:
        habit_id = db.add_habit(
            user_id=user_id,
            title=habit["title"],
            description=habit["description"],
            time=habit["time"],
            recurrence=habit["recurrence"]
        )
        print(f"  ✅ Создана привычка: {habit['title']} ({habit['time']})")
    
    print("✅ Примеры привычек созданы")

def main():
    """Main setup function"""
    print("""
    🤖 Настройка ИИ-Помощника для Автоматизации Дел
    ===============================================
    """)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Требуется Python 3.8 или выше")
        sys.exit(1)
    
    # Install requirements
    if not install_requirements():
        sys.exit(1)
    
    # Setup database
    if not setup_database():
        sys.exit(1)
    
    # Ask for user ID for sample data
    print("\n📋 Настройка примеров привычек")
    print("Чтобы узнать ваш Telegram User ID:")
    print("1. Напишите боту @userinfobot в Telegram")
    print("2. Или запустите бота и посмотрите в логах")
    
    user_input = input("\nВведите ваш Telegram User ID (или нажмите Enter для пропуска): ").strip()
    
    if user_input.isdigit():
        create_sample_habits(int(user_input))
    else:
        print("ℹ️ Примеры привычек пропущены. Вы можете создать их через бота.")
    
    print("""
    ✅ Настройка завершена!
    
    🚀 Для запуска бота выполните:
        python main.py
    
    📱 Ваш Telegram бот: @DobbyRossBot
    🔑 Token: 8482833220:AAHfq8pv_jBNCoeljUBtP7rgMvb26dji1mw
    
    📋 Основные команды бота:
    • /start - Запуск и главное меню
    • Задачи на сегодня - Просмотр и управление задачами
    • Создать план - Добавление новых привычек
    
    ⏰ Функции напоминаний:
    • Автоматические уведомления по времени
    • Подсветка текущих задач (🔥)
    • Быстрое переключение статуса задач
    
    🔄 Типы повторений:
    • Каждый день
    • Каждую неделю  
    • Каждый месяц
    • Один раз
    
    📝 Файлы конфигурации:
    • .env - Настройки бота
    • habits_bot.db - База данных
    • habits_bot.log - Логи работы
    """)

if __name__ == '__main__':
    main()