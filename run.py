#!/usr/bin/env python3
"""
Быстрый запуск персонального ИИ помощника
"""

import os
import sys
import subprocess
from pathlib import Path

def check_requirements():
    """Проверка установленных зависимостей"""
    try:
        import telegram
        import openai
        import schedule
        import pytz
        print("✅ Все зависимости установлены")
        return True
    except ImportError as e:
        print(f"❌ Отсутствует зависимость: {e}")
        print("Установите зависимости: pip install -r requirements.txt")
        return False

def check_config():
    """Проверка конфигурации"""
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ Файл .env не найден")
        print("Скопируйте .env.example в .env и настройте переменные")
        return False
    
    print("✅ Конфигурация найдена")
    return True

def init_database():
    """Инициализация базы данных"""
    try:
        from init_database import init_example_data
        init_example_data()
        return True
    except Exception as e:
        print(f"❌ Ошибка инициализации БД: {e}")
        return False

def main():
    """Главная функция запуска"""
    print("🤖 Персональный ИИ помощник для управления привычками")
    print("=" * 60)
    
    # Проверяем зависимости
    if not check_requirements():
        sys.exit(1)
    
    # Проверяем конфигурацию
    if not check_config():
        sys.exit(1)
    
    # Инициализируем базу данных
    print("\n📊 Инициализация базы данных...")
    if not init_database():
        sys.exit(1)
    
    # Запускаем приложение
    print("\n🚀 Запуск приложения...")
    try:
        from main import main as run_app
        run_app()
    except KeyboardInterrupt:
        print("\n👋 Приложение остановлено пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка при запуске: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()