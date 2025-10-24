#!/usr/bin/env python3
"""
Тестовый скрипт для проверки работы ИИ-помощника
"""

import sys
import os

# Добавляем текущую директорию в путь Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Тестировать импорты всех модулей"""
    print("🧪 Тестирование импортов...")
    
    try:
        from database import DatabaseManager
        print("✅ database.py - OK")
    except Exception as e:
        print(f"❌ database.py - Ошибка: {e}")
        return False
    
    try:
        from config import BOT_TOKEN, DATABASE_PATH
        print("✅ config.py - OK")
    except Exception as e:
        print(f"❌ config.py - Ошибка: {e}")
        return False
    
    try:
        from ai_learning import AILearningSystem
        print("✅ ai_learning.py - OK")
    except Exception as e:
        print(f"❌ ai_learning.py - Ошибка: {e}")
        return False
    
    try:
        from telegram_bot import HabitsBot
        print("✅ telegram_bot.py - OK")
    except Exception as e:
        print(f"❌ telegram_bot.py - Ошибка: {e}")
        return False
    
    try:
        from scheduler import ReminderScheduler
        print("✅ scheduler.py - OK")
    except Exception as e:
        print(f"❌ scheduler.py - Ошибка: {e}")
        return False
    
    return True

def test_database():
    """Тестировать работу базы данных"""
    print("\n🗄️ Тестирование базы данных...")
    
    try:
        from database import DatabaseManager
        from config import DATABASE_PATH
        
        # Создаем тестовую базу данных
        db = DatabaseManager("test_habits.db")
        print("✅ База данных создана")
        
        # Тестируем добавление пользователя
        db.add_user(12345, "test_user")
        print("✅ Пользователь добавлен")
        
        # Тестируем добавление плана
        plan_id = db.add_plan(
            user_id=12345,
            title="Тестовый план",
            description="Описание тестового плана",
            time="09:00",
            repeat_type="daily"
        )
        print(f"✅ План добавлен (ID: {plan_id})")
        
        # Тестируем получение планов
        plans = db.get_user_plans(12345)
        print(f"✅ Получено планов: {len(plans)}")
        
        # Тестируем получение планов на сегодня
        today_plans = db.get_today_plans(12345)
        print(f"✅ Планов на сегодня: {len(today_plans)}")
        
        # Удаляем тестовую базу данных
        import os
        if os.path.exists("test_habits.db"):
            os.remove("test_habits.db")
        print("✅ Тестовая база данных удалена")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка тестирования базы данных: {e}")
        return False

def test_ai_system():
    """Тестировать ИИ систему"""
    print("\n🤖 Тестирование ИИ системы...")
    
    try:
        from ai_learning import AILearningSystem
        from database import DatabaseManager
        
        db = DatabaseManager("test_ai.db")
        ai = AILearningSystem(db)
        
        # Добавляем тестовые данные
        db.add_user(12345, "test_user")
        db.add_plan(12345, "Проснуться", time="04:10", repeat_type="daily")
        db.add_plan(12345, "Отжимания", time="17:00", repeat_type="daily")
        
        # Тестируем анализ паттернов
        patterns = ai.analyze_user_patterns(12345)
        print("✅ Анализ паттернов выполнен")
        
        # Тестируем получение предложений
        suggestions = ai.get_personalized_suggestions(12345)
        print(f"✅ Получено предложений: {len(suggestions)}")
        
        # Удаляем тестовую базу данных
        import os
        if os.path.exists("test_ai.db"):
            os.remove("test_ai.db")
        print("✅ Тестовая база данных удалена")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка тестирования ИИ системы: {e}")
        return False

def main():
    """Главная функция тестирования"""
    print("🧪 Тестирование ИИ-помощника")
    print("=" * 40)
    
    success = True
    
    # Тест импортов
    if not test_imports():
        success = False
    
    # Тест базы данных
    if not test_database():
        success = False
    
    # Тест ИИ системы
    if not test_ai_system():
        success = False
    
    print("\n" + "=" * 40)
    if success:
        print("🎉 Все тесты пройдены успешно!")
        print("\nБот готов к запуску:")
        print("python run_bot.py")
    else:
        print("❌ Некоторые тесты не прошли!")
        print("Проверьте ошибки выше и исправьте их.")
        sys.exit(1)

if __name__ == "__main__":
    main()