#!/usr/bin/env python3
"""
Скрипт для инициализации базы данных с примерами привычек
"""

from database import DatabaseManager
from config import DATABASE_PATH

def init_example_data():
    """Инициализация примерами данных"""
    db = DatabaseManager(DATABASE_PATH)
    
    # Пример пользователя (ID 1)
    user_id = 1
    
    print("Инициализация базы данных...")
    
    # Создаем профиль пользователя
    db.update_user_profile(
        user_id=user_id,
        wake_up_time="04:10",
        timezone="Europe/Moscow",
        ai_memory="Пользователь просыпается в 4:10, любит утренние ритуалы"
    )
    
    # Добавляем примеры привычек
    habits = [
        {
            "name": "Почистить зубы и умыться",
            "time": "04:20",
            "repeat_type": "daily"
        },
        {
            "name": "Отжимания",
            "time": "17:00",
            "repeat_type": "daily"
        },
        {
            "name": "Урок польского",
            "time": "18:00",
            "repeat_type": "daily"
        }
    ]
    
    print("Добавление привычек...")
    for habit in habits:
        habit_id = db.add_habit(
            user_id=user_id,
            name=habit["name"],
            time=habit["time"],
            repeat_type=habit["repeat_type"]
        )
        print(f"  ✅ Добавлена привычка: {habit['name']} в {habit['time']}")
    
    # Добавляем примеры планов
    plans = [
        {
            "title": "Утренняя медитация",
            "description": "10 минут медитации после пробуждения",
            "scheduled_time": "04:30",
            "repeat_type": "daily"
        },
        {
            "title": "Чтение книги",
            "description": "30 минут чтения перед сном",
            "scheduled_time": "22:00",
            "repeat_type": "daily"
        },
        {
            "title": "Планирование недели",
            "description": "Составление планов на неделю",
            "scheduled_time": "20:00",
            "repeat_type": "weekly"
        }
    ]
    
    print("Добавление планов...")
    for plan in plans:
        plan_id = db.add_plan(
            user_id=user_id,
            title=plan["title"],
            description=plan["description"],
            scheduled_time=plan["scheduled_time"],
            repeat_type=plan["repeat_type"]
        )
        print(f"  ✅ Добавлен план: {plan['title']}")
    
    print("\n🎉 База данных инициализирована успешно!")
    print(f"📊 Создано привычек: {len(habits)}")
    print(f"📊 Создано планов: {len(plans)}")
    
    # Показываем созданные данные
    print("\n📋 Привычки пользователя:")
    user_habits = db.get_user_habits(user_id)
    for habit in user_habits:
        print(f"  • {habit['name']} в {habit['time']} ({habit['is_daily'] and 'ежедневно' or 'еженедельно' if habit['is_weekly'] else 'ежемесячно'})")
    
    print("\n📅 Планы пользователя:")
    user_plans = db.get_user_plans(user_id)
    for plan in user_plans:
        time_info = f" в {plan['scheduled_time']}" if plan['scheduled_time'] else ""
        print(f"  • {plan['title']}{time_info}")
        if plan['description']:
            print(f"    {plan['description']}")

if __name__ == "__main__":
    init_example_data()