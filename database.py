import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class TaskDatabase:
    def __init__(self, db_path: str = "tasks.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                timezone TEXT DEFAULT 'Europe/Moscow',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица задач/планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT NOT NULL,
                description TEXT,
                scheduled_time TEXT,
                repeat_type TEXT DEFAULT 'once',
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Таблица истории выполнения задач
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS task_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                user_id INTEGER,
                status TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks (id),
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, user_id: int, username: str = None, timezone: str = 'Europe/Moscow'):
        """Добавить пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO users (user_id, username, timezone)
            VALUES (?, ?, ?)
        ''', (user_id, username, timezone))
        
        conn.commit()
        conn.close()
    
    def add_task(self, user_id: int, title: str, description: str = "", 
                 scheduled_time: str = None, repeat_type: str = "once") -> int:
        """Добавить задачу"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO tasks (user_id, title, description, scheduled_time, repeat_type)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, title, description, scheduled_time, repeat_type))
        
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return task_id
    
    def get_user_tasks(self, user_id: int, status: str = None) -> List[Dict]:
        """Получить задачи пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if status:
            cursor.execute('''
                SELECT id, title, description, scheduled_time, repeat_type, status, created_at
                FROM tasks WHERE user_id = ? AND status = ?
                ORDER BY scheduled_time, created_at
            ''', (user_id, status))
        else:
            cursor.execute('''
                SELECT id, title, description, scheduled_time, repeat_type, status, created_at
                FROM tasks WHERE user_id = ?
                ORDER BY scheduled_time, created_at
            ''', (user_id,))
        
        tasks = []
        for row in cursor.fetchall():
            tasks.append({
                'id': row[0],
                'title': row[1],
                'description': row[2],
                'scheduled_time': row[3],
                'repeat_type': row[4],
                'status': row[5],
                'created_at': row[6]
            })
        
        conn.close()
        return tasks
    
    def update_task_status(self, task_id: int, user_id: int, status: str):
        """Обновить статус задачи"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Обновляем статус задачи
        cursor.execute('''
            UPDATE tasks SET status = ?, completed_at = ?
            WHERE id = ? AND user_id = ?
        ''', (status, datetime.now() if status == 'completed' else None, task_id, user_id))
        
        # Добавляем запись в историю
        cursor.execute('''
            INSERT INTO task_history (task_id, user_id, status)
            VALUES (?, ?, ?)
        ''', (task_id, user_id, status))
        
        conn.commit()
        conn.close()
    
    def get_scheduled_tasks(self, current_time: str) -> List[Dict]:
        """Получить задачи, запланированные на определенное время"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, user_id, title, description, scheduled_time, repeat_type
            FROM tasks 
            WHERE scheduled_time = ? AND status != 'completed'
        ''', (current_time,))
        
        tasks = []
        for row in cursor.fetchall():
            tasks.append({
                'id': row[0],
                'user_id': row[1],
                'title': row[2],
                'description': row[3],
                'scheduled_time': row[4],
                'repeat_type': row[5]
            })
        
        conn.close()
        return tasks
    
    def delete_task(self, task_id: int, user_id: int):
        """Удалить задачу"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM tasks WHERE id = ? AND user_id = ?
        ''', (task_id, user_id))
        
        conn.commit()
        conn.close()