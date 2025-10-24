import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token
BOT_TOKEN = "8482833220:AAHfq8pv_jBNCoeljUBtP7rgMvb26dji1mw"

# Database
DATABASE_PATH = "habits.db"

# Timezone
TIMEZONE = "Europe/Moscow"

# Default habits
DEFAULT_HABITS = [
    {"name": "Почистить зубы и умыться", "time": "04:20", "enabled": True},
    {"name": "Отжимания 50 раз", "time": "17:00", "enabled": True},
    {"name": "Урок польского 10 мин", "time": "18:00", "enabled": True}
]