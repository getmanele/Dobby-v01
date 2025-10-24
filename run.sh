#!/bin/bash

# Personal AI Assistant - Запуск бота
echo "🤖 Запуск Personal AI Assistant..."

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден. Установите Python 3.8+"
    exit 1
fi

# Проверка зависимостей
if [ ! -f "requirements.txt" ]; then
    echo "❌ Файл requirements.txt не найден"
    exit 1
fi

# Установка зависимостей
echo "📦 Установка зависимостей..."
pip3 install -r requirements.txt

# Проверка токена
if [ ! -f ".env" ]; then
    echo "❌ Файл .env не найден. Создайте его с токеном бота"
    exit 1
fi

# Создание директории для данных
mkdir -p data

# Запуск бота
echo "🚀 Запуск бота..."
python3 bot.py