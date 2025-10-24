#!/usr/bin/env python3
"""
Демонстрационный скрипт для тестирования функциональности бота
"""

import asyncio
from database import DatabaseManager
from ai_memory import AIMemory
from config import DATABASE_PATH, DEFAULT_HABITS

async def demo():
    """Демонстрация возможностей системы"""
    print("🤖 Демонстрация ИИ-помощника для управления делами")
    print("=" * 50)
    
    # Инициализируем базу данных
    db = DatabaseManager(DATABASE_PATH)
    ai = AIMemory(db)
    
    # Добавляем демонстрационные привычки
    print("📋 Инициализация привычек...")
    for habit in DEFAULT_HABITS:
        habit_id = db.add_habit(habit['name'], habit['time'])
        print(f"   ✅ Добавлена привычка: {habit['name']} в {habit['time']}")
    
    # Добавляем демонстрационные планы
    print("\n📅 Создание планов...")
    plan1_id = db.add_plan("Изучение Python", "Изучение основ программирования", "19:00", "daily")
    plan2_id = db.add_plan("Чтение книги", "Чтение 30 страниц в день", "21:00", "daily")
    plan3_id = db.add_plan("Встреча с друзьями", "Еженедельная встреча", "20:00", "weekly")
    
    print(f"   ✅ Добавлен план: Изучение Python (ежедневно в 19:00)")
    print(f"   ✅ Добавлен план: Чтение книги (ежедневно в 21:00)")
    print(f"   ✅ Добавлен план: Встреча с друзьями (еженедельно в 20:00)")
    
    # Симулируем выполнение некоторых задач
    print("\n✅ Симуляция выполнения задач...")
    habits = db.get_habits()
    
    # Отмечаем первую привычку как выполненную
    if habits:
        db.toggle_habit_status(habits[0]['id'])
        print(f"   ✅ Выполнена задача: {habits[0]['name']}")
    
    # Анализ паттернов пользователя
    print("\n🤖 Анализ ИИ...")
    patterns = ai.analyze_user_patterns(1)
    
    print(f"   📊 Процент выполнения: {patterns['completion_rate']:.1%}")
    print(f"   🕐 Активные часы: {', '.join(patterns['most_active_hours'])}")
    print(f"   📋 Типы привычек: {', '.join(patterns['favorite_habit_types'])}")
    
    print("\n💡 Рекомендации ИИ:")
    for suggestion in patterns['suggestions']:
        print(f"   {suggestion}")
    
    # Персонализированные сообщения
    print("\n🎯 Персонализированные сообщения:")
    print(f"   Утро: {ai.get_personalized_message(1, 'morning')}")
    print(f"   Вечер: {ai.get_personalized_message(1, 'evening')}")
    print(f"   Мотивация: {ai.get_personalized_message(1, 'motivation')}")
    
    # Показываем статистику
    print("\n📊 Текущая статистика:")
    habits = db.get_habits()
    plans = db.get_plans()
    
    completed_today = sum(1 for habit in habits if db.get_habit_status(habit['id']) == 'completed')
    
    print(f"   📋 Всего привычек: {len(habits)}")
    print(f"   📅 Всего планов: {len(plans)}")
    print(f"   ✅ Выполнено сегодня: {completed_today}/{len(habits)}")
    
    print("\n🎉 Демонстрация завершена!")
    print("🚀 Для запуска бота выполните: python run_bot.py")

if __name__ == "__main__":
    asyncio.run(demo())