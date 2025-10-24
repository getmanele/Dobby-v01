import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging

class DatabaseManager:
    def __init__(self, db_path: str):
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
                first_name TEXT,
                wake_up_time TEXT DEFAULT '04:10',
                reminder_time TEXT DEFAULT '04:20',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица привычек
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT NOT NULL,
                time TEXT,
                frequency TEXT DEFAULT 'daily',
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Таблица планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT NOT NULL,
                description TEXT,
                time TEXT,
                frequency TEXT DEFAULT 'daily',
                is_completed BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Таблица истории выполнения
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS completion_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                plan_id INTEGER,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                FOREIGN KEY (plan_id) REFERENCES plans (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None):
        """Добавить пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
        ''', (user_id, username, first_name))
        
        conn.commit()
        conn.close()
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        """Получить данные пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
        
        conn.close()
        
        if user:
            return {
                'user_id': user[0],
                'username': user[1],
                'first_name': user[2],
                'wake_up_time': user[3],
                'reminder_time': user[4],
                'created_at': user[5]
            }
        return None
    
    def add_plan(self, user_id: int, name: str, description: str = None, 
                 time: str = None, frequency: str = 'daily') -> int:
        """Добавить план"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO plans (user_id, name, description, time, frequency)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, name, description, time, frequency))
        
        plan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return plan_id
    
    def get_plans(self, user_id: int, active_only: bool = True) -> List[Dict]:
        """Получить планы пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute('''
                SELECT id, name, description, time, frequency, is_completed, created_at
                FROM plans 
                WHERE user_id = ? AND is_completed = 0
                ORDER BY time, created_at
            ''', (user_id,))
        else:
            cursor.execute('''
                SELECT id, name, description, time, frequency, is_completed, created_at
                FROM plans 
                WHERE user_id = ?
                ORDER BY time, created_at
            ''', (user_id,))
        
        plans = cursor.fetchall()
        conn.close()
        
        return [{
            'id': plan[0],
            'name': plan[1],
            'description': plan[2],
            'time': plan[3],
            'frequency': plan[4],
            'is_completed': bool(plan[5]),
            'created_at': plan[6]
        } for plan in plans]
    
    def toggle_plan_completion(self, user_id: int, plan_id: int) -> bool:
        """Переключить статус выполнения плана"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Получить текущий статус
        cursor.execute('SELECT is_completed FROM plans WHERE id = ? AND user_id = ?', 
                      (plan_id, user_id))
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return False
        
        new_status = not result[0]
        
        # Обновить статус
        cursor.execute('''
            UPDATE plans 
            SET is_completed = ?, completed_at = ?
            WHERE id = ? AND user_id = ?
        ''', (new_status, datetime.now() if new_status else None, plan_id, user_id))
        
        # Добавить в историю если завершено
        if new_status:
            cursor.execute('''
                INSERT INTO completion_history (user_id, plan_id)
                VALUES (?, ?)
            ''', (user_id, plan_id))
        
        conn.commit()
        conn.close()
        
        return new_status
    
    def get_today_plans(self, user_id: int) -> List[Dict]:
        """Получить планы на сегодня"""
        today = datetime.now().strftime('%Y-%m-%d')
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT p.id, p.name, p.description, p.time, p.frequency, p.is_completed
            FROM plans p
            WHERE p.user_id = ? 
            AND (
                p.frequency = 'daily' OR
                (p.frequency = 'weekly' AND date(p.created_at) <= ?) OR
                (p.frequency = 'monthly' AND date(p.created_at) <= ?)
            )
            AND p.is_completed = 0
            ORDER BY p.time, p.created_at
        ''', (user_id, today, today))
        
        plans = cursor.fetchall()
        conn.close()
        
        return [{
            'id': plan[0],
            'name': plan[1],
            'description': plan[2],
            'time': plan[3],
            'frequency': plan[4],
            'is_completed': bool(plan[5])
        } for plan in plans]
    
    def update_user_schedule(self, user_id: int, wake_up_time: str = None, 
                           reminder_time: str = None):
        """Обновить расписание пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if wake_up_time:
            updates.append('wake_up_time = ?')
            params.append(wake_up_time)
        
        if reminder_time:
            updates.append('reminder_time = ?')
            params.append(reminder_time)
        
        if updates:
            params.append(user_id)
            cursor.execute(f'''
                UPDATE users 
                SET {', '.join(updates)}
                WHERE user_id = ?
            ''', params)
        
        conn.commit()
        conn.close()