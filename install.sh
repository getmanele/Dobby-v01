#!/bin/bash

echo "🤖 Установка ИИ-помощника для управления делами"
echo "================================================"

# Проверяем Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 не найден. Установите Python 3.8 или выше"
    exit 1
fi

echo "✅ Python найден: $(python3 --version)"

# Создаем виртуальное окружение (опционально)
if [ "$1" = "--venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✅ Виртуальное окружение активировано"
fi

# Устанавливаем зависимости
echo "📦 Установка зависимостей..."
pip3 install -r requirements.txt

# Проверяем .env файл
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден. Создаю из примера..."
    cp .env.example .env
    echo "📝 Отредактируйте файл .env и укажите ваш TELEGRAM_BOT_TOKEN"
fi

# Делаем скрипт запуска исполняемым
chmod +x run.py

echo ""
echo "🎉 Установка завершена!"
echo ""
echo "📋 Следующие шаги:"
echo "1. Отредактируйте файл .env и укажите токен вашего бота"
echo "2. Запустите бота командой: python3 run.py"
echo ""
echo "📱 Ваш бот: @DobbyRossBot"
echo "🔗 Ссылка: https://t.me/DobbyRossBot"
echo ""
echo "🚀 Удачного использования!"