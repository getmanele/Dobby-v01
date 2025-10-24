#!/usr/bin/env python3
"""
Демонстрация функций ИИ-помощника
"""

import sys
import os

# Добавляем текущую директорию в путь Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def demo_database():
    """Демонстрация работы с базой данных"""
    print("🗄️ Демонстрация базы данных")
    print("-" * 30)
    
    from database import DatabaseManager
    
    # Создаем тестовую базу данных
    db = DatabaseManager("demo_habits.db")
    
    # Добавляем тестового пользователя
    user_id = 12345
    db.add_user(user_id, "demo_user")
    print(f"✅ Пользователь {user_id} добавлен")
    
    # Добавляем тестовые планы
    plans = [
        ("Проснуться", "04:10", "daily"),
        ("Почистить зубы и умыться", "04:20", "daily"),
        ("Отжимания 50 раз", "17:00", "daily"),
        ("Урок польского 10 минут", "18:00", "daily"),
        ("Генеральная уборка", "10:00", "monthly")
    ]
    
    for title, time, repeat_type in plans:
        plan_id = db.add_plan(user_id, title, f"Описание для {title}", time, repeat_type)
        print(f"✅ План '{title}' добавлен (ID: {plan_id})")
    
    # Показываем планы пользователя
    user_plans = db.get_user_plans(user_id)
    print(f"\n📋 Планы пользователя ({len(user_plans)} шт.):")
    for plan in user_plans:
        print(f"  • {plan['title']} в {plan['time']} ({plan['repeat_type']})")
    
    # Показываем планы на сегодня
    today_plans = db.get_today_plans(user_id)
    print(f"\n📅 Планы на сегодня ({len(today_plans)} шт.):")
    for plan in today_plans:
        status = "✅" if plan['is_completed'] else "⏰"
        print(f"  {status} {plan['title']} в {plan['time']}")
    
    # Удаляем тестовую базу данных
    if os.path.exists("demo_habits.db"):
        os.remove("demo_habits.db")
    print("\n✅ Демонстрация завершена")

def demo_ai_learning():
    """Демонстрация ИИ системы"""
    print("\n🤖 Демонстрация ИИ системы")
    print("-" * 30)
    
    from database import DatabaseManager
    from ai_learning import AILearningSystem
    
    # Создаем тестовую базу данных
    db = DatabaseManager("demo_ai.db")
    ai = AILearningSystem(db)
    
    # Добавляем тестового пользователя с данными
    user_id = 12345
    db.add_user(user_id, "demo_user")
    
    # Добавляем тестовые планы для анализа
    test_plans = [
        ("Проснуться", "04:10", "daily"),
        ("Утренняя зарядка", "04:30", "daily"),
        ("Отжимания", "17:00", "daily"),
        ("Урок польского", "18:00", "daily"),
        ("Чтение", "20:00", "daily")
    ]
    
    for title, time, repeat_type in test_plans:
        db.add_plan(user_id, title, f"Описание для {title}", time, repeat_type)
    
    print("✅ Тестовые данные добавлены")
    
    # Анализируем паттерны пользователя
    patterns = ai.analyze_user_patterns(user_id)
    print("\n📊 Анализ паттернов:")
    
    wake_pattern = patterns.get('wake_time_pattern', {})
    print(f"  • Время пробуждения: {wake_pattern.get('pattern', 'Не определено')}")
    print(f"  • Стабильность: {wake_pattern.get('confidence', 0):.2f}")
    
    activity_patterns = patterns.get('activity_patterns', {})
    print(f"  • Утренние активности: {activity_patterns.get('morning_activities', 0)}")
    print(f"  • Дневные активности: {activity_patterns.get('afternoon_activities', 0)}")
    print(f"  • Вечерние активности: {activity_patterns.get('evening_activities', 0)}")
    
    completion_patterns = patterns.get('completion_patterns', {})
    print(f"  • Общее количество планов: {completion_patterns.get('total_plans', 0)}")
    print(f"  • Уровень продуктивности: {completion_patterns.get('productivity_level', 'Неизвестно')}")
    
    # Получаем персонализированные предложения
    suggestions = ai.get_personalized_suggestions(user_id)
    print(f"\n💡 Персонализированные предложения ({len(suggestions)} шт.):")
    for i, suggestion in enumerate(suggestions, 1):
        print(f"  {i}. {suggestion}")
    
    # Предсказываем оптимальное время для новой активности
    optimal_time = ai.predict_optimal_time(user_id, "спорт")
    print(f"\n⏰ Рекомендуемое время для спорта: {optimal_time}")
    
    # Удаляем тестовую базу данных
    if os.path.exists("demo_ai.db"):
        os.remove("demo_ai.db")
    print("\n✅ Демонстрация ИИ завершена")

def demo_telegram_commands():
    """Демонстрация команд Telegram бота"""
    print("\n📱 Демонстрация команд Telegram бота")
    print("-" * 40)
    
    commands = [
        ("/start", "Запустить бота и показать главное меню"),
        ("/help", "Показать справку по всем командам"),
        ("/plans", "Показать все ваши планы"),
        ("/today", "Показать планы на сегодня"),
        ("/add_plan", "Добавить новый план")
    ]
    
    print("Доступные команды:")
    for command, description in commands:
        print(f"  {command:<12} - {description}")
    
    print("\nИнтерактивные кнопки:")
    buttons = [
        "📋 Мои планы",
        "📅 Сегодня", 
        "➕ Добавить план",
        "⚙️ Настройки",
        "✅/⏰ Отметить выполнение",
        "🔄/❌ Переключить статус плана"
    ]
    
    for button in buttons:
        print(f"  • {button}")
    
    print("\n✅ Демонстрация команд завершена")

def main():
    """Главная функция демонстрации"""
    print("🎭 Демонстрация функций ИИ-помощника")
    print("=" * 50)
    
    try:
        # Демонстрация базы данных
        demo_database()
        
        # Демонстрация ИИ системы
        demo_ai_learning()
        
        # Демонстрация команд
        demo_telegram_commands()
        
        print("\n" + "=" * 50)
        print("🎉 Демонстрация завершена!")
        print("\nДля запуска реального бота:")
        print("python start.py")
        
    except Exception as e:
        print(f"\n❌ Ошибка демонстрации: {e}")
        print("Убедитесь, что все зависимости установлены:")
        print("python install.py")

if __name__ == "__main__":
    main()