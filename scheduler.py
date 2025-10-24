import asyncio
import datetime
import logging
from typing import List, Dict
import schedule
import time
from threading import Thread

from telegram import Bot
from database import HabitsDatabase
from config import TELEGRAM_BOT_TOKEN

logger = logging.getLogger(__name__)

class TaskScheduler:
    def __init__(self):
        self.db = HabitsDatabase()
        self.bot = Bot(token=TELEGRAM_BOT_TOKEN)
        self.running = False
    
    async def send_reminder(self, user_id: int, task: Dict):
        """Send reminder message to user"""
        try:
            message = f"⏰ Напоминание!\n\n📝 {task['title']}"
            if task['description']:
                message += f"\n📄 {task['description']}"
            
            # Add quick action buttons
            from telegram import InlineKeyboardButton, InlineKeyboardMarkup
            
            keyboard = [
                [InlineKeyboardButton("✅ Выполнено", callback_data=f"quick_complete_{task['id']}")],
                [InlineKeyboardButton("📋 Показать все задачи", callback_data="show_tasks")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await self.bot.send_message(
                chat_id=user_id,
                text=message,
                reply_markup=reply_markup
            )
            
            logger.info(f"Sent reminder to user {user_id} for task: {task['title']}")
            
        except Exception as e:
            logger.error(f"Failed to send reminder to user {user_id}: {e}")
    
    def check_reminders(self):
        """Check for tasks that need reminders"""
        current_time = datetime.datetime.now().time()
        current_time_str = current_time.strftime("%H:%M")
        
        # Get all users with active habits
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        # Find habits that should trigger reminders now
        cursor.execute('''
            SELECT DISTINCT h.user_id, h.id, h.title, h.description, h.time
            FROM habits h
            WHERE h.is_active = 1 
            AND h.time = ?
            AND h.recurrence IN ('daily', 'weekly', 'monthly')
        ''', (current_time_str,))
        
        reminders = cursor.fetchall()
        conn.close()
        
        # Send reminders asynchronously
        if reminders:
            asyncio.create_task(self._send_reminders_batch(reminders))
    
    async def _send_reminders_batch(self, reminders: List[tuple]):
        """Send batch of reminders"""
        for user_id, task_id, title, description, time in reminders:
            task = {
                'id': task_id,
                'title': title,
                'description': description,
                'time': time
            }
            await self.send_reminder(user_id, task)
    
    def start_scheduler(self):
        """Start the task scheduler"""
        self.running = True
        
        # Schedule reminder checks every minute
        schedule.every().minute.do(self.check_reminders)
        
        logger.info("Task scheduler started")
        
        while self.running:
            schedule.run_pending()
            time.sleep(1)
    
    def stop_scheduler(self):
        """Stop the task scheduler"""
        self.running = False
        logger.info("Task scheduler stopped")
    
    def run_in_thread(self):
        """Run scheduler in separate thread"""
        scheduler_thread = Thread(target=self.start_scheduler, daemon=True)
        scheduler_thread.start()
        return scheduler_thread

# Example usage for testing reminders
async def test_reminder():
    """Test reminder functionality"""
    scheduler = TaskScheduler()
    
    # Add a test habit (you would normally do this through the bot)
    test_user_id = 123456789  # Replace with actual user ID
    current_time = datetime.datetime.now()
    reminder_time = (current_time + datetime.timedelta(minutes=1)).strftime("%H:%M")
    
    habit_id = scheduler.db.add_habit(
        user_id=test_user_id,
        title="Тестовое напоминание",
        description="Это тестовое напоминание для проверки работы бота",
        time=reminder_time,
        recurrence="daily"
    )
    
    print(f"Added test habit with ID {habit_id} for time {reminder_time}")
    
    # Start scheduler
    scheduler.run_in_thread()
    
    # Keep running for testing
    await asyncio.sleep(120)  # Wait 2 minutes
    scheduler.stop_scheduler()

if __name__ == '__main__':
    # Run test
    asyncio.run(test_reminder())