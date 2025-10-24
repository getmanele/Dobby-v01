import sqlite3
import datetime
from typing import List, Dict, Optional
from config import DATABASE_PATH

class HabitsDatabase:
    def __init__(self):
        self.db_path = DATABASE_PATH
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    timezone TEXT DEFAULT 'Europe/Moscow',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Habits/Plans table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS habits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    title TEXT NOT NULL,
                    description TEXT,
                    time TEXT,  -- Format: HH:MM
                    recurrence TEXT,  -- daily, weekly, monthly, once
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Task completions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS task_completions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    habit_id INTEGER,
                    user_id INTEGER,
                    completion_date DATE,
                    is_completed BOOLEAN DEFAULT 0,
                    completed_at TIMESTAMP,
                    FOREIGN KEY (habit_id) REFERENCES habits (id),
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            conn.commit()
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None):
        """Add or update user in database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
            ''', (user_id, username, first_name))
            conn.commit()
    
    def add_habit(self, user_id: int, title: str, description: str = None, 
                  time: str = None, recurrence: str = 'daily') -> int:
        """Add new habit/plan"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO habits (user_id, title, description, time, recurrence)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, title, description, time, recurrence))
            conn.commit()
            return cursor.lastrowid
    
    def get_user_habits(self, user_id: int) -> List[Dict]:
        """Get all active habits for user"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, title, description, time, recurrence, created_at
                FROM habits 
                WHERE user_id = ? AND is_active = 1
                ORDER BY time ASC
            ''', (user_id,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def get_today_tasks(self, user_id: int) -> List[Dict]:
        """Get today's tasks with completion status"""
        today = datetime.date.today()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT h.id, h.title, h.description, h.time, h.recurrence,
                       COALESCE(tc.is_completed, 0) as is_completed,
                       tc.completed_at
                FROM habits h
                LEFT JOIN task_completions tc ON h.id = tc.habit_id 
                    AND tc.completion_date = ? AND tc.user_id = ?
                WHERE h.user_id = ? AND h.is_active = 1
                ORDER BY h.time ASC
            ''', (today, user_id, user_id))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def toggle_task_completion(self, user_id: int, habit_id: int) -> bool:
        """Toggle task completion status for today"""
        today = datetime.date.today()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Check if completion record exists
            cursor.execute('''
                SELECT id, is_completed FROM task_completions
                WHERE habit_id = ? AND user_id = ? AND completion_date = ?
            ''', (habit_id, user_id, today))
            
            result = cursor.fetchone()
            
            if result:
                # Update existing record
                completion_id, current_status = result
                new_status = not current_status
                cursor.execute('''
                    UPDATE task_completions 
                    SET is_completed = ?, completed_at = ?
                    WHERE id = ?
                ''', (new_status, datetime.datetime.now() if new_status else None, completion_id))
            else:
                # Create new completion record
                cursor.execute('''
                    INSERT INTO task_completions (habit_id, user_id, completion_date, is_completed, completed_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (habit_id, user_id, today, True, datetime.datetime.now()))
                new_status = True
            
            conn.commit()
            return new_status
    
    def get_habit_by_id(self, habit_id: int) -> Optional[Dict]:
        """Get habit by ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, user_id, title, description, time, recurrence
                FROM habits WHERE id = ?
            ''', (habit_id,))
            
            result = cursor.fetchone()
            if result:
                columns = [desc[0] for desc in cursor.description]
                return dict(zip(columns, result))
            return None