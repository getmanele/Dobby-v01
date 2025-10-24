import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pytz

class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных с необходимыми таблицами"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Таблица для привычек
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                time TEXT NOT NULL,
                is_daily BOOLEAN DEFAULT 1,
                is_weekly BOOLEAN DEFAULT 0,
                is_monthly BOOLEAN DEFAULT 0,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица для выполнения привычек
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS habit_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'completed',
                FOREIGN KEY (habit_id) REFERENCES habits (id)
            )
        ''')
        
        # Таблица для планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                scheduled_time TEXT,
                repeat_type TEXT DEFAULT 'daily',
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица для выполнения планов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plan_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'completed',
                FOREIGN KEY (plan_id) REFERENCES plans (id)
            )
        ''')
        
        # Таблица для пользовательских данных и привычек ИИ
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id INTEGER PRIMARY KEY,
                wake_up_time TEXT DEFAULT '04:10',
                timezone TEXT DEFAULT 'Europe/Moscow',
                ai_memory TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_habit(self, user_id: int, name: str, time: str, repeat_type: str = 'daily') -> int:
        """Добавить новую привычку"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        is_daily = repeat_type == 'daily'
        is_weekly = repeat_type == 'weekly'
        is_monthly = repeat_type == 'monthly'
        
        cursor.execute('''
            INSERT INTO habits (user_id, name, time, is_daily, is_weekly, is_monthly)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, name, time, is_daily, is_weekly, is_monthly))
        
        habit_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return habit_id
    
    def add_plan(self, user_id: int, title: str, description: str = None, 
                scheduled_time: str = None, repeat_type: str = 'daily') -> int:
        """Добавить новый план"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO plans (user_id, title, description, scheduled_time, repeat_type)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, title, description, scheduled_time, repeat_type))
        
        plan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return plan_id
    
    def get_user_habits(self, user_id: int) -> List[Dict]:
        """Получить все привычки пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, time, is_daily, is_weekly, is_monthly, is_active
            FROM habits 
            WHERE user_id = ? AND is_active = 1
            ORDER BY time
        ''', (user_id,))
        
        habits = []
        for row in cursor.fetchall():
            habits.append({
                'id': row[0],
                'name': row[1],
                'time': row[2],
                'is_daily': bool(row[3]),
                'is_weekly': bool(row[4]),
                'is_monthly': bool(row[5]),
                'is_active': bool(row[6])
            })
        
        conn.close()
        return habits
    
    def get_user_plans(self, user_id: int) -> List[Dict]:
        """Получить все планы пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, title, description, scheduled_time, repeat_type, is_active
            FROM plans 
            WHERE user_id = ? AND is_active = 1
            ORDER BY scheduled_time
        ''', (user_id,))
        
        plans = []
        for row in cursor.fetchall():
            plans.append({
                'id': row[0],
                'title': row[1],
                'description': row[2],
                'scheduled_time': row[3],
                'repeat_type': row[4],
                'is_active': bool(row[5])
            })
        
        conn.close()
        return plans
    
    def mark_habit_completed(self, user_id: int, habit_id: int) -> bool:
        """Отметить привычку как выполненную"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Проверяем, существует ли привычка
        cursor.execute('SELECT id FROM habits WHERE id = ? AND user_id = ?', (habit_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return False
        
        # Добавляем запись о выполнении
        cursor.execute('''
            INSERT INTO habit_completions (habit_id, user_id, status)
            VALUES (?, ?, 'completed')
        ''', (habit_id, user_id))
        
        conn.commit()
        conn.close()
        return True
    
    def mark_plan_completed(self, user_id: int, plan_id: int) -> bool:
        """Отметить план как выполненный"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Проверяем, существует ли план
        cursor.execute('SELECT id FROM plans WHERE id = ? AND user_id = ?', (plan_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return False
        
        # Добавляем запись о выполнении
        cursor.execute('''
            INSERT INTO plan_completions (plan_id, user_id, status)
            VALUES (?, ?, 'completed')
        ''', (plan_id, user_id))
        
        conn.commit()
        conn.close()
        return True
    
    def is_habit_completed_today(self, user_id: int, habit_id: int) -> bool:
        """Проверить, выполнена ли привычка сегодня"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute('''
            SELECT id FROM habit_completions 
            WHERE habit_id = ? AND user_id = ? 
            AND DATE(completed_at) = ?
        ''', (habit_id, user_id, today))
        
        result = cursor.fetchone() is not None
        conn.close()
        return result
    
    def is_plan_completed_today(self, user_id: int, plan_id: int) -> bool:
        """Проверить, выполнен ли план сегодня"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute('''
            SELECT id FROM plan_completions 
            WHERE plan_id = ? AND user_id = ? 
            AND DATE(completed_at) = ?
        ''', (plan_id, user_id, today))
        
        result = cursor.fetchone() is not None
        conn.close()
        return result
    
    def update_user_profile(self, user_id: int, wake_up_time: str = None, 
                          timezone: str = None, ai_memory: str = None):
        """Обновить профиль пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Проверяем, существует ли профиль
        cursor.execute('SELECT user_id FROM user_profiles WHERE user_id = ?', (user_id,))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO user_profiles (user_id, wake_up_time, timezone, ai_memory)
                VALUES (?, ?, ?, ?)
            ''', (user_id, wake_up_time or '04:10', timezone or 'Europe/Moscow', ai_memory or ''))
        else:
            updates = []
            params = []
            
            if wake_up_time:
                updates.append('wake_up_time = ?')
                params.append(wake_up_time)
            if timezone:
                updates.append('timezone = ?')
                params.append(timezone)
            if ai_memory:
                updates.append('ai_memory = ?')
                params.append(ai_memory)
            
            if updates:
                updates.append('updated_at = CURRENT_TIMESTAMP')
                params.append(user_id)
                
                cursor.execute(f'''
                    UPDATE user_profiles 
                    SET {', '.join(updates)}
                    WHERE user_id = ?
                ''', params)
        
        conn.commit()
        conn.close()
    
    def get_user_profile(self, user_id: int) -> Dict:
        """Получить профиль пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT wake_up_time, timezone, ai_memory
            FROM user_profiles 
            WHERE user_id = ?
        ''', (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'wake_up_time': row[0],
                'timezone': row[1],
                'ai_memory': row[2] or ''
            }
        else:
            return {
                'wake_up_time': '04:10',
                'timezone': 'Europe/Moscow',
                'ai_memory': ''
            }