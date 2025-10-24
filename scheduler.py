"""
Task scheduler and reminder system
"""
import logging
from datetime import datetime, timedelta
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot
from database import Database

logger = logging.getLogger(__name__)


class TaskScheduler:
    """Manages task scheduling and reminders"""
    
    def __init__(self, bot: Bot, db: Database, timezone):
        self.bot = bot
        self.db = db
        self.scheduler = AsyncIOScheduler(timezone=timezone)
        self.timezone = timezone
    
    def start(self):
        """Start the scheduler"""
        # Check for task reminders every minute
        self.scheduler.add_job(
            self.check_task_reminders,
            CronTrigger(second=0),  # Run every minute at 0 seconds
            id='check_reminders'
        )
        
        # Reset daily tasks at midnight
        self.scheduler.add_job(
            self.reset_daily_tasks,
            CronTrigger(hour=0, minute=0),
            id='reset_daily_tasks'
        )
        
        self.scheduler.start()
        logger.info("Task scheduler started")
    
    async def check_task_reminders(self):
        """Check if any tasks need reminders"""
        try:
            now = datetime.now(self.timezone)
            current_time = now.time()
            
            # Get all users (in a real app, you'd want to paginate this)
            session = self.db.get_session()
            from database import User, Task
            
            users = session.query(User).all()
            
            for user in users:
                # Get incomplete tasks for this user
                tasks = session.query(Task).filter_by(
                    user_id=user.id,
                    is_completed=False
                ).all()
                
                for task in tasks:
                    if task.time and self.should_send_reminder(task, current_time, now):
                        await self.send_task_reminder(user.telegram_id, task)
                        task.last_reminded = now
                        session.commit()
            
            session.close()
        except Exception as e:
            logger.error(f"Error checking task reminders: {e}")
    
    def should_send_reminder(self, task, current_time, now):
        """Check if a reminder should be sent for this task"""
        if not task.time:
            return False
        
        # Check if task time matches current time (within 1 minute)
        task_hour = task.time.hour
        task_minute = task.time.minute
        
        if current_time.hour != task_hour or current_time.minute != task_minute:
            return False
        
        # Check if we already sent a reminder in the last hour
        if task.last_reminded:
            time_since_last = (now - task.last_reminded).total_seconds() / 60
            if time_since_last < 60:  # Don't send more than once per hour
                return False
        
        # Check if task matches today's schedule
        if task.recurrence == 'daily':
            return True
        elif task.recurrence == 'weekly' and task.day_of_week == now.weekday():
            return True
        elif task.recurrence == 'monthly' and task.day_of_month == now.day:
            return True
        elif task.recurrence == 'once':
            return True
        
        return False
    
    async def send_task_reminder(self, telegram_id, task):
        """Send a reminder message to user"""
        try:
            message = f"🔔 <b>Напоминание!</b>\n\n"
            message += f"⏰ Пора: <b>{task.title}</b>\n"
            if task.description:
                message += f"📝 {task.description}"
            
            await self.bot.send_message(
                chat_id=telegram_id,
                text=message,
                parse_mode='HTML'
            )
            logger.info(f"Sent reminder for task {task.id} to user {telegram_id}")
        except Exception as e:
            logger.error(f"Error sending reminder to {telegram_id}: {e}")
    
    async def reset_daily_tasks(self):
        """Reset all daily recurring tasks for all users"""
        try:
            session = self.db.get_session()
            from database import User
            
            users = session.query(User).all()
            for user in users:
                self.db.reset_daily_tasks(user.id)
            
            logger.info("Reset daily tasks for all users")
            session.close()
        except Exception as e:
            logger.error(f"Error resetting daily tasks: {e}")
    
    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        logger.info("Task scheduler stopped")
