"""
Модуль для работы с базой данных задач и привычек
"""
import sqlite3
import json
from datetime import datetime, time
from typing import List, Dict, Optional, Tuple


class TaskDatabase:
    def __init__(self, db_path: str = "tasks.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Создает подключение к базе данных"""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """Инициализация базы данных"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Таблица задач
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                time TEXT NOT NULL,
                repeat_type TEXT NOT NULL,
                is_completed INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Таблица для отслеживания выполненных задач по датам
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                completion_date DATE NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks (id),
                UNIQUE(task_id, completion_date)
            )
        """)
        
        # Таблица привычек и статистики
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_stats (
                user_id INTEGER PRIMARY KEY,
                total_tasks_completed INTEGER DEFAULT 0,
                streak_days INTEGER DEFAULT 0,
                last_activity_date DATE
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_task(self, user_id: int, title: str, time_str: str, 
                 repeat_type: str = "daily", description: str = "") -> int:
        """
        Добавляет новую задачу
        
        Args:
            user_id: ID пользователя
            title: Название задачи
            time_str: Время в формате "HH:MM"
            repeat_type: Тип повторения (daily, weekly, monthly, once)
            description: Описание задачи
        
        Returns:
            ID созданной задачи
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO tasks (user_id, title, description, time, repeat_type)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, title, description, time_str, repeat_type))
        
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return task_id
    
    def get_user_tasks(self, user_id: int) -> List[Dict]:
        """Получает все задачи пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, title, description, time, repeat_type, is_completed
            FROM tasks
            WHERE user_id = ?
            ORDER BY time
        """, (user_id,))
        
        tasks = []
        for row in cursor.fetchall():
            tasks.append({
                'id': row[0],
                'title': row[1],
                'description': row[2],
                'time': row[3],
                'repeat_type': row[4],
                'is_completed': bool(row[5])
            })
        
        conn.close()
        return tasks
    
    def get_task_by_id(self, task_id: int) -> Optional[Dict]:
        """Получает задачу по ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, user_id, title, description, time, repeat_type, is_completed
            FROM tasks
            WHERE id = ?
        """, (task_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'user_id': row[1],
                'title': row[2],
                'description': row[3],
                'time': row[4],
                'repeat_type': row[5],
                'is_completed': bool(row[6])
            }
        return None
    
    def toggle_task_completion(self, task_id: int, date: str = None) -> bool:
        """
        Переключает статус выполнения задачи
        
        Args:
            task_id: ID задачи
            date: Дата в формате YYYY-MM-DD (если None, используется сегодня)
        
        Returns:
            True если задача отмечена как выполненная, False если снята отметка
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Проверяем, выполнена ли уже задача на эту дату
        cursor.execute("""
            SELECT id FROM task_completions
            WHERE task_id = ? AND completion_date = ?
        """, (task_id, date))
        
        existing = cursor.fetchone()
        
        if existing:
            # Убираем отметку о выполнении
            cursor.execute("""
                DELETE FROM task_completions
                WHERE task_id = ? AND completion_date = ?
            """, (task_id, date))
            is_completed = False
        else:
            # Добавляем отметку о выполнении
            cursor.execute("""
                INSERT INTO task_completions (task_id, completion_date)
                VALUES (?, ?)
            """, (task_id, date))
            is_completed = True
        
        conn.commit()
        conn.close()
        
        return is_completed
    
    def is_task_completed_today(self, task_id: int) -> bool:
        """Проверяет, выполнена ли задача сегодня"""
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id FROM task_completions
            WHERE task_id = ? AND completion_date = ?
        """, (task_id, today))
        
        result = cursor.fetchone()
        conn.close()
        
        return result is not None
    
    def delete_task(self, task_id: int) -> bool:
        """Удаляет задачу"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Удаляем историю выполнения
        cursor.execute("DELETE FROM task_completions WHERE task_id = ?", (task_id,))
        # Удаляем саму задачу
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0
    
    def get_tasks_by_time(self, time_str: str) -> List[Dict]:
        """Получает все задачи на определенное время"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, user_id, title, description, time, repeat_type
            FROM tasks
            WHERE time = ?
        """, (time_str,))
        
        tasks = []
        for row in cursor.fetchall():
            tasks.append({
                'id': row[0],
                'user_id': row[1],
                'title': row[2],
                'description': row[3],
                'time': row[4],
                'repeat_type': row[5]
            })
        
        conn.close()
        return tasks
    
    def update_user_stats(self, user_id: int):
        """Обновляет статистику пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        today = datetime.now().strftime("%Y-%m-%d")
        
        cursor.execute("""
            INSERT OR REPLACE INTO user_stats (user_id, total_tasks_completed, last_activity_date)
            VALUES (
                ?,
                COALESCE((SELECT total_tasks_completed FROM user_stats WHERE user_id = ?), 0) + 1,
                ?
            )
        """, (user_id, user_id, today))
        
        conn.commit()
        conn.close()
    
    def get_user_stats(self, user_id: int) -> Dict:
        """Получает статистику пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT total_tasks_completed, streak_days, last_activity_date
            FROM user_stats
            WHERE user_id = ?
        """, (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'total_completed': row[0],
                'streak_days': row[1],
                'last_activity': row[2]
            }
        return {'total_completed': 0, 'streak_days': 0, 'last_activity': None}
