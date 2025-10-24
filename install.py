#!/usr/bin/env python3
"""
Скрипт для установки зависимостей ИИ-помощника
"""

import subprocess
import sys
import os

def install_requirements():
    """Установить зависимости из requirements.txt"""
    try:
        print("🔧 Установка зависимостей...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Зависимости успешно установлены!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки зависимостей: {e}")
        return False
    except FileNotFoundError:
        print("❌ Файл requirements.txt не найден!")
        return False

def check_python_version():
    """Проверить версию Python"""
    if sys.version_info < (3, 8):
        print("❌ Требуется Python 3.8 или выше!")
        print(f"Текущая версия: {sys.version}")
        return False
    else:
        print(f"✅ Python версия: {sys.version}")
        return True

def create_env_file():
    """Создать файл .env если его нет"""
    if not os.path.exists('.env'):
        print("📝 Создание файла .env...")
        with open('.env', 'w', encoding='utf-8') as f:
            f.write("""# Telegram Bot Configuration
BOT_TOKEN=8482833220:AAHfq8pv_jBNCoeljUBtP7rgMvb26dji1mw

# Database Configuration
DATABASE_PATH=habits_planner.db

# Timezone Configuration
TIMEZONE=Europe/Kiev

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=habits_bot.log
""")
        print("✅ Файл .env создан!")
    else:
        print("✅ Файл .env уже существует")

def main():
    """Главная функция установки"""
    print("🤖 Установка ИИ-помощника для управления делами")
    print("=" * 50)
    
    # Проверка версии Python
    if not check_python_version():
        sys.exit(1)
    
    # Создание .env файла
    create_env_file()
    
    # Установка зависимостей
    if not install_requirements():
        sys.exit(1)
    
    print("\n🎉 Установка завершена!")
    print("\nДля запуска бота выполните:")
    print("python run_bot.py")
    print("\nИли:")
    print("python main.py")

if __name__ == "__main__":
    main()