import openai
import json
from typing import Dict, List, Optional
from datetime import datetime
import pytz

class AIAssistant:
    def __init__(self, api_key: str):
        self.client = openai.OpenAI(api_key=api_key)
        self.memory_file = "ai_memory.json"
        self.load_memory()
    
    def load_memory(self):
        """Загрузить память ИИ из файла"""
        try:
            with open(self.memory_file, 'r', encoding='utf-8') as f:
                self.memory = json.load(f)
        except FileNotFoundError:
            self.memory = {
                "user_habits": {},
                "user_preferences": {},
                "conversation_history": [],
                "learned_patterns": {}
            }
    
    def save_memory(self):
        """Сохранить память ИИ в файл"""
        with open(self.memory_file, 'w', encoding='utf-8') as f:
            json.dump(self.memory, f, ensure_ascii=False, indent=2)
    
    def update_user_habits(self, user_id: int, habits: List[Dict]):
        """Обновить информацию о привычках пользователя"""
        if str(user_id) not in self.memory["user_habits"]:
            self.memory["user_habits"][str(user_id)] = {}
        
        for habit in habits:
            self.memory["user_habits"][str(user_id)][habit['name']] = {
                'time': habit['time'],
                'frequency': 'daily' if habit['is_daily'] else 'weekly' if habit['is_weekly'] else 'monthly',
                'last_updated': datetime.now().isoformat()
            }
        
        self.save_memory()
    
    def learn_from_conversation(self, user_id: int, message: str, response: str):
        """Изучить паттерны из разговора"""
        if str(user_id) not in self.memory["conversation_history"]:
            self.memory["conversation_history"] = []
        
        self.memory["conversation_history"].append({
            'user_id': user_id,
            'message': message,
            'response': response,
            'timestamp': datetime.now().isoformat()
        })
        
        # Ограничиваем историю последними 100 сообщениями
        if len(self.memory["conversation_history"]) > 100:
            self.memory["conversation_history"] = self.memory["conversation_history"][-100:]
        
        self.save_memory()
    
    def generate_response(self, user_id: int, message: str, context: Dict = None) -> str:
        """Сгенерировать ответ ИИ на основе контекста и памяти"""
        
        # Получаем контекст пользователя
        user_context = self.get_user_context(user_id)
        
        # Формируем системный промпт
        system_prompt = f"""
        Ты - персональный ИИ помощник для управления привычками и планами. 
        
        Контекст пользователя:
        - Время пробуждения: {user_context.get('wake_up_time', '04:10')}
        - Часовой пояс: {user_context.get('timezone', 'Europe/Moscow')}
        - Текущие привычки: {user_context.get('habits', [])}
        - Текущие планы: {user_context.get('plans', [])}
        
        Твоя задача:
        1. Помогать пользователю следовать расписанию
        2. Напоминать о важных делах
        3. Анализировать паттерны поведения
        4. Предлагать улучшения в расписании
        5. Поддерживать мотивацию
        
        Отвечай на русском языке, будь дружелюбным и мотивирующим.
        """
        
        # Добавляем контекст текущего времени
        moscow_tz = pytz.timezone('Europe/Moscow')
        current_time = datetime.now(moscow_tz)
        time_context = f"Текущее время: {current_time.strftime('%H:%M, %d.%m.%Y')}"
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"{time_context}\n\nСообщение пользователя: {message}"}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            
            # Сохраняем разговор в память
            self.learn_from_conversation(user_id, message, ai_response)
            
            return ai_response
            
        except Exception as e:
            return f"Извините, произошла ошибка при обработке вашего сообщения: {str(e)}"
    
    def get_user_context(self, user_id: int) -> Dict:
        """Получить контекст пользователя для ИИ"""
        user_habits = self.memory["user_habits"].get(str(user_id), {})
        user_preferences = self.memory["user_preferences"].get(str(user_id), {})
        
        return {
            'wake_up_time': user_preferences.get('wake_up_time', '04:10'),
            'timezone': user_preferences.get('timezone', 'Europe/Moscow'),
            'habits': list(user_habits.keys()),
            'plans': user_preferences.get('plans', [])
        }
    
    def analyze_habits_pattern(self, user_id: int) -> str:
        """Анализировать паттерны привычек пользователя"""
        user_habits = self.memory["user_habits"].get(str(user_id), {})
        
        if not user_habits:
            return "У вас пока нет зарегистрированных привычек. Давайте создадим первую!"
        
        analysis = "Анализ ваших привычек:\n\n"
        
        for habit_name, habit_data in user_habits.items():
            frequency = habit_data.get('frequency', 'daily')
            time = habit_data.get('time', 'не указано')
            analysis += f"• {habit_name} - {frequency}, время: {time}\n"
        
        return analysis
    
    def suggest_improvements(self, user_id: int) -> str:
        """Предложить улучшения в расписании"""
        user_context = self.get_user_context(user_id)
        wake_up_time = user_context.get('wake_up_time', '04:10')
        
        suggestions = [
            f"Вы просыпаетесь в {wake_up_time} - отличное время для продуктивного дня!",
            "Рекомендую добавить 10-минутную медитацию после пробуждения",
            "Не забывайте пить воду - поставьте напоминание каждые 2 часа",
            "Вечером полезно записывать 3 хороших события дня"
        ]
        
        return "Предложения для улучшения вашего дня:\n\n" + "\n".join(f"• {s}" for s in suggestions)
    
    def get_motivational_message(self, user_id: int) -> str:
        """Получить мотивирующее сообщение"""
        messages = [
            "Отличная работа! Продолжайте в том же духе! 💪",
            "Каждый день - это новая возможность стать лучше! 🌟",
            "Ваши привычки формируют ваше будущее. Вы на правильном пути! 🚀",
            "Небольшие шаги каждый день приводят к большим результатам! ⭐",
            "Вы делаете это! Продолжайте двигаться к своим целям! 🎯"
        ]
        
        import random
        return random.choice(messages)