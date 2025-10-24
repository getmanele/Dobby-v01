# 📦 Краткая инструкция по установке

## Шаг 1: Установка Python

### macOS:
```bash
# Через Homebrew (рекомендуется)
brew install python3

# Или скачайте с официального сайта
# https://www.python.org/downloads/
```

Проверка установки:
```bash
python3 --version
# Должно показать: Python 3.8.0 или выше
```

## Шаг 2: Установка зависимостей

Откройте Терминал и перейдите в папку проекта:

```bash
cd /workspace
pip3 install -r requirements.txt
```

Если появляется ошибка "pip3 not found":
```bash
python3 -m pip install -r requirements.txt
```

## Шаг 3: Настройка

Файл `.env` уже создан с вашим токеном. 

**Важно!** Измените часовой пояс в файле `.env`:

Для Польши:
```
TIMEZONE=Europe/Warsaw
```

Для России (Москва):
```
TIMEZONE=Europe/Moscow
```

## Шаг 4: Запуск

### Простой запуск:
```bash
python3 bot.py
```

### Или через скрипт:
```bash
./start.sh
```

### Запуск в фоновом режиме (рекомендуется):
```bash
# Установите screen
brew install screen

# Запустите бота в screen
screen -S dobbybot
python3 bot.py

# Отключитесь: Ctrl+A затем D
# Вернитесь: screen -r dobbybot
```

## Шаг 5: Первое использование

1. Откройте Telegram
2. Найдите: [@DobbyRossBot](https://t.me/DobbyRossBot)
3. Нажмите "Start"
4. Используйте меню!

## 🎯 Быстрая настройка задач

Хотите сразу добавить примеры задач? 

Сначала узнайте свой Telegram ID:
1. Откройте [@userinfobot](https://t.me/userinfobot)
2. Отправьте любое сообщение
3. Скопируйте ваш ID (например: 123456789)

Затем запустите:
```bash
python3 quick_setup.py 123456789
```

Это добавит ваши задачи:
- 04:20 - Почистить зубы и умыться
- 17:00 - Отжимания 50 раз  
- 18:00 - Урок польского языка 10 мин

## ❓ Проблемы?

### "ModuleNotFoundError: No module named 'telegram'"

Решение:
```bash
pip3 install python-telegram-bot==20.7
```

### "Permission denied: ./start.sh"

Решение:
```bash
chmod +x start.sh
```

### Бот не отвечает

1. Проверьте, что бот запущен
2. Убедитесь, что токен правильный в `.env`
3. Проверьте интернет-соединение

## 📞 Контакты бота

- Telegram: [@DobbyRossBot](https://t.me/DobbyRossBot)
- Токен: `8482833220:AAHfq8pv_jBNCoeljUBtP7rgMvb26dji1mw`

## ⚡ Быстрые команды

```bash
# Запуск бота
python3 bot.py

# Запуск в фоне (screen)
screen -S dobbybot
python3 bot.py
# Ctrl+A затем D для отключения

# Вернуться к боту
screen -r dobbybot

# Остановить бота
# Нажмите Ctrl+C в окне с ботом

# Посмотреть логи (если запущено через start.sh)
tail -f bot.log
```

## 🎉 Готово!

Теперь ваш личный AI помощник работает!

Добавляйте задачи через бота и получайте напоминания в нужное время.

---

**Полная документация**: [README.md](README.md)
