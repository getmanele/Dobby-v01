import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Configuration
TELEGRAM_TOKEN = "8482833220:AAHfq8pv_jBNCoeljUBtP7rgMvb26dji1mw"
TELEGRAM_BOT_USERNAME = "DobbyRossBot"

# Database Configuration
DATABASE_PATH = "habits_and_plans.db"

# AI Configuration (OpenAI)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Timezone Configuration
TIMEZONE = "Europe/Moscow"

# Notification Settings
NOTIFICATION_ENABLED = True