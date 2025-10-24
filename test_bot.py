#!/usr/bin/env python3
"""
Test script for Habits Bot
"""

import asyncio
import sys
from database import HabitsDatabase
from config import TELEGRAM_BOT_TOKEN

def test_database():
    """Test database functionality"""
    print("🧪 Тестирование базы данных...")
    
    try:
        db = HabitsDatabase()
        
        # Test user creation
        test_user_id = 123456789
        db.add_user(test_user_id, "test_user", "Test User")
        print("✅ Пользователь создан")
        
        # Test habit creation
        habit_id = db.add_habit(
            user_id=test_user_id,
            title="Тестовая привычка",
            description="Описание тестовой привычки",
            time="09:00",
            recurrence="daily"
        )
        print(f"✅ Привычка создана с ID: {habit_id}")
        
        # Test getting habits
        habits = db.get_user_habits(test_user_id)
        print(f"✅ Получено привычек: {len(habits)}")
        
        # Test today's tasks
        tasks = db.get_today_tasks(test_user_id)
        print(f"✅ Задач на сегодня: {len(tasks)}")
        
        # Test task completion toggle
        is_completed = db.toggle_task_completion(test_user_id, habit_id)
        print(f"✅ Статус задачи изменен на: {'выполнено' if is_completed else 'не выполнено'}")
        
        print("✅ Все тесты базы данных прошли успешно!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка тестирования базы данных: {e}")
        return False

def test_config():
    """Test configuration"""
    print("🧪 Тестирование конфигурации...")
    
    if not TELEGRAM_BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN не найден")
        return False
    
    if len(TELEGRAM_BOT_TOKEN.split(':')) != 2:
        print("❌ Неверный формат TELEGRAM_BOT_TOKEN")
        return False
    
    print("✅ Конфигурация корректна!")
    return True

async def test_bot_import():
    """Test bot import"""
    print("🧪 Тестирование импорта бота...")
    
    try:
        from bot import HabitsBot
        bot = HabitsBot()
        print("✅ Бот импортирован успешно!")
        return True
    except Exception as e:
        print(f"❌ Ошибка импорта бота: {e}")
        return False

async def test_scheduler_import():
    """Test scheduler import"""
    print("🧪 Тестирование импорта планировщика...")
    
    try:
        from scheduler import TaskScheduler
        scheduler = TaskScheduler()
        print("✅ Планировщик импортирован успешно!")
        return True
    except Exception as e:
        print(f"❌ Ошибка импорта планировщика: {e}")
        return False

async def main():
    """Run all tests"""
    print("""
    🧪 Тестирование ИИ-Помощника
    ============================
    """)
    
    tests_passed = 0
    total_tests = 4
    
    # Test configuration
    if test_config():
        tests_passed += 1
    
    # Test database
    if test_database():
        tests_passed += 1
    
    # Test bot import
    if await test_bot_import():
        tests_passed += 1
    
    # Test scheduler import
    if await test_scheduler_import():
        tests_passed += 1
    
    print(f"\n📊 Результаты тестирования: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("""
        ✅ Все тесты прошли успешно!
        
        🚀 Готово к запуску:
            python main.py
        
        📱 Ваш бот: @DobbyRossBot
        """)
        return True
    else:
        print("""
        ❌ Некоторые тесты не прошли!
        
        🔧 Проверьте:
        1. Установлены ли все зависимости: pip install -r requirements.txt
        2. Корректен ли токен в .env файле
        3. Есть ли права на запись в текущую директорию
        """)
        return False

if __name__ == '__main__':
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Тестирование прервано")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)