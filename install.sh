#!/bin/bash

echo "🤖 Установка ИИ-помощника для управления делами..."

# Проверяем наличие Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден. Установите Python 3.8+ и попробуйте снова."
    exit 1
fi

# Создаем виртуальное окружение
echo "📦 Создание виртуального окружения..."
python3 -m venv venv

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Устанавливаем зависимости
echo "📚 Установка зависимостей..."
pip install --upgrade pip
pip install -r requirements.txt

# Создаем директорию для логов
mkdir -p logs

# Делаем скрипт запуска исполняемым
chmod +x run_bot.py

echo "✅ Установка завершена!"
echo ""
echo "🚀 Для запуска бота выполните:"
echo "   source venv/bin/activate"
echo "   python run_bot.py"
echo ""
echo "📱 Найдите бота в Telegram: @DobbyRossBot"
echo "💬 Отправьте команду /start для начала работы"