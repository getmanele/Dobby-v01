"""
Script to set up initial tasks based on user's example
Run this after starting the bot for the first time
"""
from datetime import time
from database import Database

def setup_initial_tasks(telegram_id):
    """
    Set up initial tasks for a user
    
    Example tasks:
    - 04:20 - Reminder (wake up was at 04:10)
    - Morning routine: brush teeth and wash face
    - 17:00 - Push-ups 50 times
    - 18:00 - Polish lesson 10 minutes
    """
    db = Database()
    
    # Get or create user
    user = db.get_or_create_user(telegram_id=telegram_id)
    
    # Morning reminder at 4:20
    db.add_task(
        user_id=user.id,
        title="⏰ Утреннее напоминание",
        description="Пора вставать!",
        time=time(hour=4, minute=20),
        recurrence='daily'
    )
    
    # Morning routine - brush teeth
    db.add_task(
        user_id=user.id,
        title="🦷 Почистить зубы",
        description="Утренняя гигиена",
        time=time(hour=4, minute=25),
        recurrence='daily'
    )
    
    # Morning routine - wash face
    db.add_task(
        user_id=user.id,
        title="💧 Умыться",
        description="Утренняя гигиена",
        time=time(hour=4, minute=30),
        recurrence='daily'
    )
    
    # Push-ups at 17:00
    db.add_task(
        user_id=user.id,
        title="💪 Отжимания",
        description="50 раз",
        time=time(hour=17, minute=0),
        recurrence='daily'
    )
    
    # Polish lesson at 18:00
    db.add_task(
        user_id=user.id,
        title="🇵🇱 Урок польского",
        description="10 минут занятий",
        time=time(hour=18, minute=0),
        recurrence='daily'
    )
    
    print(f"✅ Initial tasks created for user {telegram_id}")
    print("Tasks:")
    tasks = db.get_user_tasks(user.id, include_completed=False)
    for task in tasks:
        print(f"  - {task.title} at {task.time}")


if __name__ == '__main__':
    # Replace with your actual Telegram ID
    # You can get it by messaging the bot and checking the logs
    print("To set up initial tasks, you need your Telegram ID")
    print("Start the bot with: python bot.py")
    print("Send /start to the bot")
    print("Check the logs for your Telegram ID")
    print()
    telegram_id = input("Enter your Telegram ID: ")
    
    try:
        telegram_id = int(telegram_id)
        setup_initial_tasks(telegram_id)
    except ValueError:
        print("❌ Invalid Telegram ID")
