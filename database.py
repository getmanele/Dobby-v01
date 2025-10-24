import sqlite3
import json
from datetime import datetime, date
from typing import List, Dict, Optional
import logging

class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных с необходимыми таблицами"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                wake_up_time TEXT DEFAULT '04:10',
                reminder_time TEXT DEFAULT '04:20',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT NOT NULL,
                description TEXT,
                time TEXT,
                repeat_type TEXT DEFAULT 'daily', -- daily, weekly, monthly, once
                repeat_day INTEGER, -- для weekly: 1-7 (пн-вс), для monthly: 1-31
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Таблица выполнения планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plan_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER,
                user_id INTEGER,
                completion_date DATE,
                is_completed BOOLEAN DEFAULT 0,
                completed_at TIMESTAMP,
                FOREIGN KEY (plan_id) REFERENCES plans (id),
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Таблица привычек пользователя (для ИИ обучения)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                pattern_type TEXT, -- wake_time, sleep_time, activity_pattern
                pattern_data TEXT, -- JSON данные о паттерне
                confidence REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, user_id: int, username: str = None):
        """Добавить нового пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username) 
            VALUES (?, ?)
        ''', (user_id, username))
        
        conn.commit()
        conn.close()
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        """Получить данные пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            return {
                'user_id': result[0],
                'username': result[1],
                'wake_up_time': result[2],
                'reminder_time': result[3],
                'created_at': result[4]
            }
        return None
    
    def add_plan(self, user_id: int, title: str, description: str = None, 
                 time: str = None, repeat_type: str = 'daily', repeat_day: int = None) -> int:
        """Добавить новый план"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO plans (user_id, title, description, time, repeat_type, repeat_day)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, title, description, time, repeat_type, repeat_day))
        
        plan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return plan_id
    
    def get_user_plans(self, user_id: int, active_only: bool = True) -> List[Dict]:
        """Получить планы пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = 'SELECT * FROM plans WHERE user_id = ?'
        params = [user_id]
        
        if active_only:
            query += ' AND is_active = 1'
        
        query += ' ORDER BY time ASC, title ASC'
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        conn.close()
        
        plans = []
        for result in results:
            plans.append({
                'id': result[0],
                'user_id': result[1],
                'title': result[2],
                'description': result[3],
                'time': result[4],
                'repeat_type': result[5],
                'repeat_day': result[6],
                'is_active': result[7],
                'created_at': result[8]
            })
        
        return plans
    
    def toggle_plan_completion(self, plan_id: int, user_id: int, completion_date: date = None) -> bool:
        """Переключить статус выполнения плана"""
        if completion_date is None:
            completion_date = date.today()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Проверяем, есть ли уже запись на эту дату
        cursor.execute('''
            SELECT id, is_completed FROM plan_completions 
            WHERE plan_id = ? AND user_id = ? AND completion_date = ?
        ''', (plan_id, user_id, completion_date))
        
        result = cursor.fetchone()
        
        if result:
            # Обновляем существующую запись
            new_status = not result[1]
            cursor.execute('''
                UPDATE plan_completions 
                SET is_completed = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (new_status, result[0]))
        else:
            # Создаем новую запись
            cursor.execute('''
                INSERT INTO plan_completions (plan_id, user_id, completion_date, is_completed)
                VALUES (?, ?, ?, 1)
            ''', (plan_id, user_id, completion_date))
        
        conn.commit()
        conn.close()
        
        return True
    
    def get_plan_completion_status(self, plan_id: int, user_id: int, completion_date: date = None) -> bool:
        """Получить статус выполнения плана на определенную дату"""
        if completion_date is None:
            completion_date = date.today()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT is_completed FROM plan_completions 
            WHERE plan_id = ? AND user_id = ? AND completion_date = ?
        ''', (plan_id, user_id, completion_date))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else False
    
    def get_all_users(self) -> List[Dict]:
        """Получить всех пользователей"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT user_id, username, wake_up_time, reminder_time FROM users')
        results = cursor.fetchall()
        
        conn.close()
        
        users = []
        for result in results:
            users.append({
                'user_id': result[0],
                'username': result[1],
                'wake_up_time': result[2],
                'reminder_time': result[3]
            })
        
        return users
    
    def get_today_plans(self, user_id: int) -> List[Dict]:
        """Получить планы на сегодня"""
        today = date.today()
        weekday = today.weekday() + 1  # 1-7 (пн-вс)
        day_of_month = today.day
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Получаем планы, которые должны выполняться сегодня
        cursor.execute('''
            SELECT p.*, pc.is_completed 
            FROM plans p
            LEFT JOIN plan_completions pc ON p.id = pc.plan_id 
                AND pc.user_id = ? AND pc.completion_date = ?
            WHERE p.user_id = ? AND p.is_active = 1
            AND (
                p.repeat_type = 'daily' OR
                (p.repeat_type = 'weekly' AND p.repeat_day = ?) OR
                (p.repeat_type = 'monthly' AND p.repeat_day = ?) OR
                (p.repeat_type = 'once' AND DATE(p.created_at) = ?)
            )
            ORDER BY p.time ASC
        ''', (user_id, today, user_id, weekday, day_of_month, today))
        
        results = cursor.fetchall()
        conn.close()
        
        plans = []
        for result in results:
            plans.append({
                'id': result[0],
                'user_id': result[1],
                'title': result[2],
                'description': result[3],
                'time': result[4],
                'repeat_type': result[5],
                'repeat_day': result[6],
                'is_active': result[7],
                'created_at': result[8],
                'is_completed': result[9] if result[9] is not None else False
            })
        
        return plans