import sqlite3
import json
from datetime import datetime, date
from typing import List, Dict, Optional

class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Таблица привычек
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                time TEXT NOT NULL,
                enabled BOOLEAN DEFAULT 1,
                repeat_type TEXT DEFAULT 'daily',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица выполненных задач
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS completed_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER,
                completed_date DATE,
                completed_time TIMESTAMP,
                status TEXT DEFAULT 'completed',
                FOREIGN KEY (habit_id) REFERENCES habits (id)
            )
        ''')
        
        # Таблица планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                scheduled_time TEXT,
                repeat_type TEXT DEFAULT 'once',
                enabled BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица пользовательских данных
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE,
                wake_up_time TEXT DEFAULT '04:10',
                preferences TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_habit(self, name: str, time: str, repeat_type: str = 'daily') -> int:
        """Добавить привычку"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO habits (name, time, repeat_type) VALUES (?, ?, ?)',
            (name, time, repeat_type)
        )
        habit_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return habit_id
    
    def get_habits(self) -> List[Dict]:
        """Получить все привычки"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM habits WHERE enabled = 1 ORDER BY time')
        habits = []
        for row in cursor.fetchall():
            habits.append({
                'id': row[0],
                'name': row[1],
                'time': row[2],
                'enabled': bool(row[3]),
                'repeat_type': row[4],
                'created_at': row[5]
            })
        conn.close()
        return habits
    
    def toggle_habit_status(self, habit_id: int, completed_date: str = None):
        """Переключить статус выполнения привычки"""
        if completed_date is None:
            completed_date = date.today().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Проверяем, была ли уже выполнена сегодня
        cursor.execute(
            'SELECT id FROM completed_tasks WHERE habit_id = ? AND completed_date = ?',
            (habit_id, completed_date)
        )
        
        if cursor.fetchone():
            # Удаляем запись о выполнении
            cursor.execute(
                'DELETE FROM completed_tasks WHERE habit_id = ? AND completed_date = ?',
                (habit_id, completed_date)
            )
            status = 'not_completed'
        else:
            # Добавляем запись о выполнении
            cursor.execute(
                'INSERT INTO completed_tasks (habit_id, completed_date, completed_time) VALUES (?, ?, ?)',
                (habit_id, completed_date, datetime.now().isoformat())
            )
            status = 'completed'
        
        conn.commit()
        conn.close()
        return status
    
    def get_habit_status(self, habit_id: int, completed_date: str = None) -> str:
        """Получить статус привычки на определенную дату"""
        if completed_date is None:
            completed_date = date.today().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'SELECT id FROM completed_tasks WHERE habit_id = ? AND completed_date = ?',
            (habit_id, completed_date)
        )
        
        result = cursor.fetchone()
        conn.close()
        return 'completed' if result else 'not_completed'
    
    def add_plan(self, name: str, description: str, scheduled_time: str, repeat_type: str = 'once') -> int:
        """Добавить план"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO plans (name, description, scheduled_time, repeat_type) VALUES (?, ?, ?, ?)',
            (name, description, scheduled_time, repeat_type)
        )
        plan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return plan_id
    
    def get_plans(self) -> List[Dict]:
        """Получить все планы"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM plans WHERE enabled = 1 ORDER BY scheduled_time')
        plans = []
        for row in cursor.fetchall():
            plans.append({
                'id': row[0],
                'name': row[1],
                'description': row[2],
                'scheduled_time': row[3],
                'repeat_type': row[4],
                'enabled': bool(row[5]),
                'created_at': row[6]
            })
        conn.close()
        return plans
    
    def get_user_data(self, user_id: int) -> Optional[Dict]:
        """Получить данные пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM user_data WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'user_id': row[1],
                'wake_up_time': row[2],
                'preferences': json.loads(row[3]) if row[3] else {},
                'created_at': row[4]
            }
        return None
    
    def update_user_data(self, user_id: int, wake_up_time: str = None, preferences: Dict = None):
        """Обновить данные пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Проверяем, существует ли пользователь
        cursor.execute('SELECT id FROM user_data WHERE user_id = ?', (user_id,))
        if cursor.fetchone():
            # Обновляем существующего пользователя
            if wake_up_time:
                cursor.execute('UPDATE user_data SET wake_up_time = ? WHERE user_id = ?', (wake_up_time, user_id))
            if preferences:
                cursor.execute('UPDATE user_data SET preferences = ? WHERE user_id = ?', (json.dumps(preferences), user_id))
        else:
            # Создаем нового пользователя
            cursor.execute(
                'INSERT INTO user_data (user_id, wake_up_time, preferences) VALUES (?, ?, ?)',
                (user_id, wake_up_time or '04:10', json.dumps(preferences or {}))
            )
        
        conn.commit()
        conn.close()