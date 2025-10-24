#!/usr/bin/env python3
"""
Скрипт для настройки Personal AI Assistant на Mac
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """Проверка версии Python"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Требуется Python 3.8 или выше")
        print(f"Текущая версия: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} - OK")
    return True

def check_system():
    """Проверка системы"""
    if platform.system() != "Darwin":
        print("❌ Этот скрипт предназначен для macOS")
        return False
    print("✅ macOS - OK")
    return True

def install_dependencies():
    """Установка зависимостей"""
    print("📦 Установка зависимостей...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True)
        print("✅ Зависимости установлены")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки зависимостей: {e}")
        return False

def create_launchd_plist():
    """Создание plist файла для автозапуска"""
    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.personalai.assistant</string>
    <key>ProgramArguments</key>
    <array>
        <string>{sys.executable}</string>
        <string>{os.path.abspath('bot.py')}</string>
    </array>
    <key>WorkingDirectory</key>
    <string>{os.path.abspath('.')}</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{os.path.abspath('bot.log')}</string>
    <key>StandardErrorPath</key>
    <string>{os.path.abspath('bot_error.log')}</string>
</dict>
</plist>"""
    
    plist_path = Path.home() / "Library" / "LaunchAgents" / "com.personalai.assistant.plist"
    plist_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(plist_path, 'w') as f:
        f.write(plist_content)
    
    print(f"✅ Plist файл создан: {plist_path}")
    return plist_path

def setup_autostart():
    """Настройка автозапуска"""
    print("🚀 Настройка автозапуска...")
    
    plist_path = create_launchd_plist()
    
    try:
        # Загружаем plist
        subprocess.run(["launchctl", "load", str(plist_path)], check=True)
        print("✅ Автозапуск настроен")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка настройки автозапуска: {e}")
        return False

def create_desktop_shortcut():
    """Создание ярлыка на рабочем столе"""
    desktop = Path.home() / "Desktop"
    shortcut_path = desktop / "Personal AI Assistant.command"
    
    script_content = f"""#!/bin/bash
cd "{os.path.abspath('.')}"
python3 bot.py
"""
    
    with open(shortcut_path, 'w') as f:
        f.write(script_content)
    
    # Делаем файл исполняемым
    os.chmod(shortcut_path, 0o755)
    
    print(f"✅ Ярлык создан: {shortcut_path}")

def create_data_directory():
    """Создание директории для данных"""
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    print("✅ Директория для данных создана")

def check_telegram_token():
    """Проверка наличия токена Telegram"""
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ Файл .env не найден")
        print("Создайте файл .env с токеном бота:")
        print("TELEGRAM_TOKEN=your_bot_token_here")
        return False
    
    with open(env_file, 'r') as f:
        content = f.read()
        if "TELEGRAM_TOKEN=" not in content or "your_bot_token_here" in content:
            print("❌ Токен Telegram не настроен в .env")
            return False
    
    print("✅ Токен Telegram настроен")
    return True

def main():
    """Основная функция настройки"""
    print("🤖 Настройка Personal AI Assistant для macOS")
    print("=" * 50)
    
    # Проверки
    if not check_system():
        return False
    
    if not check_python_version():
        return False
    
    if not check_telegram_token():
        return False
    
    # Установка
    if not install_dependencies():
        return False
    
    create_data_directory()
    create_desktop_shortcut()
    
    # Настройка автозапуска (опционально)
    response = input("Настроить автозапуск при входе в систему? (y/n): ").lower()
    if response == 'y':
        setup_autostart()
    
    print("\n🎉 Настройка завершена!")
    print("\nДля запуска бота:")
    print("1. Дважды кликните на ярлык 'Personal AI Assistant' на рабочем столе")
    print("2. Или выполните: python3 bot.py")
    print("3. Или используйте: ./run.sh")
    
    print("\nДля остановки автозапуска:")
    print("launchctl unload ~/Library/LaunchAgents/com.personalai.assistant.plist")
    
    return True

if __name__ == "__main__":
    main()