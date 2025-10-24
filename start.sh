#!/bin/bash

# Скрипт для запуска бота DobbyRoss

echo "🤖 Запуск DobbyRoss Bot..."
echo ""

# Проверка зависимостей
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 не установлен!"
    echo "   Установите его с https://www.python.org/"
    exit 1
fi

# Проверка наличия .env файла
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден!"
    echo "   Создайте его на основе .env.example"
    exit 1
fi

# Проверка установки зависимостей
echo "📦 Проверка зависимостей..."
pip3 list | grep -q python-telegram-bot
if [ $? -ne 0 ]; then
    echo "📥 Установка зависимостей..."
    pip3 install -r requirements.txt
fi

echo ""
echo "✅ Все готово! Запуск бота..."
echo "   Нажмите Ctrl+C для остановки"
echo ""

# Запуск бота
python3 bot.py
