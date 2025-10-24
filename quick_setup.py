"""
Скрипт для быстрой настройки начальных задач
Добавляет примеры задач из описания
"""
import sys
from database import TaskDatabase

def setup_example_tasks(user_id: int):
    """
    Добавляет примеры задач для пользователя
    
    Args:
        user_id: Ваш Telegram ID (можно узнать у @userinfobot)
    """
    db = TaskDatabase()
    
    print("🚀 Настройка примеров задач...")
    
    # Пример 1: Утренняя рутина
    db.add_task(
        user_id=user_id,
        title="Почистить зубы и умыться",
        time_str="04:20",
        repeat_type="daily",
        description="Утренняя гигиена"
    )
    print("✅ Добавлена задача: Почистить зубы и умыться (04:20)")
    
    # Пример 2: Отжимания
    db.add_task(
        user_id=user_id,
        title="Отжимания 50 раз",
        time_str="17:00",
        repeat_type="daily",
        description="Физическая активность"
    )
    print("✅ Добавлена задача: Отжимания 50 раз (17:00)")
    
    # Пример 3: Урок польского
    db.add_task(
        user_id=user_id,
        title="Урок польского языка 10 мин",
        time_str="18:00",
        repeat_type="daily",
        description="Изучение языка"
    )
    print("✅ Добавлена задача: Урок польского языка (18:00)")
    
    print("\n🎉 Готово! Задачи добавлены.")
    print("📱 Откройте бота в Telegram и нажмите '📋 Мои задачи'")


if __name__ == "__main__":
    print("=" * 60)
    print("🤖 DobbyRoss Bot - Быстрая настройка задач")
    print("=" * 60)
    print()
    
    if len(sys.argv) > 1:
        try:
            user_id = int(sys.argv[1])
        except ValueError:
            print("❌ Ошибка: USER_ID должен быть числом")
            sys.exit(1)
    else:
        print("💡 Для добавления примеров задач нужен ваш Telegram ID")
        print("   Его можно узнать у бота @userinfobot в Telegram\n")
        
        user_input = input("Введите ваш Telegram ID (или Enter для пропуска): ").strip()
        
        if not user_input:
            print("\n⚠️  Задачи не добавлены.")
            print("   Вы можете добавить их вручную через бота.")
            sys.exit(0)
        
        try:
            user_id = int(user_input)
        except ValueError:
            print("❌ Ошибка: ID должен быть числом")
            sys.exit(1)
    
    print()
    setup_example_tasks(user_id)
    print()
    print("=" * 60)
    print("📖 Совет: Запустите бота командой: python3 bot.py")
    print("=" * 60)
