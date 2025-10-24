"""
Database models for task management system
"""
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Time, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User model to store Telegram user information"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    timezone = Column(String, default='Europe/Moscow')
    created_at = Column(DateTime, default=datetime.utcnow)
    
    tasks = relationship("Task", back_populates="user", cascade="all, delete-orphan")


class Task(Base):
    """Task model for storing user tasks and habits"""
    __tablename__ = 'tasks'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    time = Column(Time, nullable=True)  # Time of day for the task
    is_completed = Column(Boolean, default=False)
    
    # Recurrence settings
    recurrence = Column(String, default='once')  # once, daily, weekly, monthly
    day_of_week = Column(Integer, nullable=True)  # 0=Monday, 6=Sunday for weekly tasks
    day_of_month = Column(Integer, nullable=True)  # Day of month for monthly tasks
    
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    last_reminded = Column(DateTime, nullable=True)
    
    user = relationship("User", back_populates="tasks")
    
    def __repr__(self):
        return f"<Task(id={self.id}, title='{self.title}', time={self.time})>"


class Database:
    """Database manager class"""
    
    def __init__(self, db_path='sqlite:///tasks.db'):
        self.engine = create_engine(db_path, echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
    
    def get_session(self):
        return self.Session()
    
    def get_or_create_user(self, telegram_id, username=None, first_name=None):
        """Get existing user or create new one"""
        session = self.get_session()
        try:
            user = session.query(User).filter_by(telegram_id=telegram_id).first()
            if not user:
                user = User(
                    telegram_id=telegram_id,
                    username=username,
                    first_name=first_name
                )
                session.add(user)
                session.commit()
            return user
        finally:
            session.close()
    
    def add_task(self, user_id, title, description=None, time=None, recurrence='once', 
                 day_of_week=None, day_of_month=None):
        """Add a new task"""
        session = self.get_session()
        try:
            task = Task(
                user_id=user_id,
                title=title,
                description=description,
                time=time,
                recurrence=recurrence,
                day_of_week=day_of_week,
                day_of_month=day_of_month
            )
            session.add(task)
            session.commit()
            return task
        finally:
            session.close()
    
    def get_user_tasks(self, user_id, include_completed=False):
        """Get all tasks for a user"""
        session = self.get_session()
        try:
            query = session.query(Task).filter_by(user_id=user_id)
            if not include_completed:
                query = query.filter_by(is_completed=False)
            return query.order_by(Task.time).all()
        finally:
            session.close()
    
    def toggle_task_status(self, task_id):
        """Toggle task completion status"""
        session = self.get_session()
        try:
            task = session.query(Task).filter_by(id=task_id).first()
            if task:
                task.is_completed = not task.is_completed
                task.completed_at = datetime.utcnow() if task.is_completed else None
                session.commit()
                return task
            return None
        finally:
            session.close()
    
    def reset_daily_tasks(self, user_id):
        """Reset all daily recurring tasks for a user"""
        session = self.get_session()
        try:
            tasks = session.query(Task).filter_by(
                user_id=user_id,
                recurrence='daily',
                is_completed=True
            ).all()
            for task in tasks:
                task.is_completed = False
                task.completed_at = None
            session.commit()
        finally:
            session.close()
    
    def delete_task(self, task_id):
        """Delete a task"""
        session = self.get_session()
        try:
            task = session.query(Task).filter_by(id=task_id).first()
            if task:
                session.delete(task)
                session.commit()
                return True
            return False
        finally:
            session.close()
