#!/usr/bin/env python3
"""
Скрипт для быстрого запуска ИИ-помощника
"""

import os
import sys
import subprocess

def check_requirements():
    """Проверить установлены ли зависимости"""
    try:
        import telegram
        import schedule
        import dotenv
        return True
    except ImportError:
        return False

def install_requirements():
    """Установить зависимости"""
    print("🔧 Установка зависимостей...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        return True
    except subprocess.CalledProcessError:
        return False

def main():
    """Главная функция"""
    print("🤖 ИИ-помощник для управления делами")
    print("=" * 40)
    
    # Проверяем зависимости
    if not check_requirements():
        print("❌ Зависимости не установлены")
        if install_requirements():
            print("✅ Зависимости установлены")
        else:
            print("❌ Ошибка установки зависимостей")
            print("Попробуйте запустить: python install.py")
            return
    
    # Проверяем наличие .env файла
    if not os.path.exists('.env'):
        print("📝 Создание файла .env...")
        with open('.env', 'w') as f:
            f.write("""BOT_TOKEN=8482833220:AAHfq8pv_jBNCoeljUBtP7rgMvb26dji1mw
DATABASE_PATH=habits_planner.db
TIMEZONE=Europe/Kiev
LOG_LEVEL=INFO
LOG_FILE=habits_bot.log""")
        print("✅ Файл .env создан")
    
    print("\n🚀 Запуск бота...")
    print("Для остановки нажмите Ctrl+C")
    print("=" * 40)
    
    # Запускаем бота
    try:
        from main import main as run_main
        run_main()
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        print("Проверьте логи в файле habits_bot.log")

if __name__ == "__main__":
    main()