#!/bin/bash

# ИИ-Помощник для Автоматизации Дел - Скрипт запуска
# Personal AI Habits Tracker - Startup Script

echo "🤖 Запуск ИИ-Помощника для Автоматизации Дел"
echo "=============================================="

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 не найден. Установите Python 3.8 или выше."
    exit 1
fi

# Проверка зависимостей
echo "📦 Проверка зависимостей..."
if ! python3 -c "import telegram" &> /dev/null; then
    echo "📦 Установка зависимостей..."
    pip3 install -r requirements.txt
fi

# Проверка конфигурации
if [ ! -f ".env" ]; then
    echo "❌ Файл .env не найден. Создайте его с токеном бота."
    exit 1
fi

# Запуск тестов
echo "🧪 Запуск тестов..."
if ! python3 test_bot.py; then
    echo "❌ Тесты не прошли. Проверьте конфигурацию."
    exit 1
fi

# Запуск бота
echo "🚀 Запуск бота..."
echo "📱 Ваш Telegram бот: @DobbyRossBot"
echo "🛑 Для остановки: Ctrl+C"
echo ""

python3 main.py