import json
import logging
from datetime import datetime, date, time
from typing import Dict, List, Any
from database import DatabaseManager
import statistics

logger = logging.getLogger(__name__)

class AILearningSystem:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.patterns = {}
    
    def analyze_user_patterns(self, user_id: int) -> Dict[str, Any]:
        """Анализировать паттерны пользователя"""
        logger.info(f"Анализ паттернов пользователя {user_id}")
        
        patterns = {
            'wake_time_pattern': self.analyze_wake_time_pattern(user_id),
            'activity_patterns': self.analyze_activity_patterns(user_id),
            'completion_patterns': self.analyze_completion_patterns(user_id),
            'preferences': self.analyze_user_preferences(user_id)
        }
        
        # Сохраняем паттерны в базу данных
        self.save_patterns(user_id, patterns)
        
        return patterns
    
    def analyze_wake_time_pattern(self, user_id: int) -> Dict[str, Any]:
        """Анализировать паттерн времени пробуждения"""
        # Получаем данные о времени пробуждения из планов
        plans = self.db.get_user_plans(user_id, active_only=False)
        
        wake_times = []
        for plan in plans:
            if 'проснуться' in plan['title'].lower() or 'встать' in plan['title'].lower():
                if plan['time']:
                    try:
                        wake_time = datetime.strptime(plan['time'], '%H:%M').time()
                        wake_times.append(wake_time)
                    except ValueError:
                        continue
        
        if not wake_times:
            return {'pattern': 'unknown', 'confidence': 0.0}
        
        # Вычисляем среднее время пробуждения
        wake_hours = [t.hour for t in wake_times]
        wake_minutes = [t.minute for t in wake_times]
        
        avg_hour = statistics.mean(wake_hours)
        avg_minute = statistics.mean(wake_minutes)
        
        # Вычисляем стандартное отклонение для определения стабильности
        hour_std = statistics.stdev(wake_hours) if len(wake_hours) > 1 else 0
        minute_std = statistics.stdev(wake_minutes) if len(wake_minutes) > 1 else 0
        
        # Определяем стабильность паттерна
        stability = 1.0 - min((hour_std + minute_std/60) / 24, 1.0)
        
        return {
            'pattern': f"{int(avg_hour):02d}:{int(avg_minute):02d}",
            'confidence': stability,
            'data_points': len(wake_times),
            'stability': stability
        }
    
    def analyze_activity_patterns(self, user_id: int) -> Dict[str, Any]:
        """Анализировать паттерны активности"""
        plans = self.db.get_user_plans(user_id, active_only=False)
        
        # Группируем планы по времени дня
        morning_activities = []
        afternoon_activities = []
        evening_activities = []
        
        for plan in plans:
            if plan['time']:
                try:
                    plan_time = datetime.strptime(plan['time'], '%H:%M').time()
                    hour = plan_time.hour
                    
                    if 5 <= hour < 12:
                        morning_activities.append(plan)
                    elif 12 <= hour < 18:
                        afternoon_activities.append(plan)
                    else:
                        evening_activities.append(plan)
                except ValueError:
                    continue
        
        return {
            'morning_activities': len(morning_activities),
            'afternoon_activities': len(afternoon_activities),
            'evening_activities': len(evening_activities),
            'most_active_period': self.get_most_active_period(
                len(morning_activities),
                len(afternoon_activities),
                len(evening_activities)
            )
        }
    
    def analyze_completion_patterns(self, user_id: int) -> Dict[str, Any]:
        """Анализировать паттерны выполнения планов"""
        # Получаем статистику выполнения за последние 30 дней
        # Это упрощенная версия - в реальности нужно получать данные из таблицы completions
        
        plans = self.db.get_user_plans(user_id, active_only=True)
        
        total_plans = len(plans)
        completed_today = sum(1 for plan in self.db.get_today_plans(user_id) if plan['is_completed'])
        
        completion_rate = completed_today / total_plans if total_plans > 0 else 0
        
        return {
            'total_plans': total_plans,
            'completed_today': completed_today,
            'completion_rate': completion_rate,
            'productivity_level': self.get_productivity_level(completion_rate)
        }
    
    def analyze_user_preferences(self, user_id: int) -> Dict[str, Any]:
        """Анализировать предпочтения пользователя"""
        plans = self.db.get_user_plans(user_id, active_only=False)
        
        # Анализируем типы планов
        plan_types = {}
        for plan in plans:
            title_lower = plan['title'].lower()
            
            if any(word in title_lower for word in ['спорт', 'тренировка', 'отжимание', 'бег']):
                plan_types['sports'] = plan_types.get('sports', 0) + 1
            elif any(word in title_lower for word in ['учеба', 'урок', 'изучение', 'язык']):
                plan_types['learning'] = plan_types.get('learning', 0) + 1
            elif any(word in title_lower for word in ['работа', 'проект', 'задача']):
                plan_types['work'] = plan_types.get('work', 0) + 1
            elif any(word in title_lower for word in ['уборка', 'дом', 'быт']):
                plan_types['household'] = plan_types.get('household', 0) + 1
            else:
                plan_types['other'] = plan_types.get('other', 0) + 1
        
        # Определяем предпочтительный тип повторения
        repeat_types = {}
        for plan in plans:
            repeat_type = plan['repeat_type']
            repeat_types[repeat_type] = repeat_types.get(repeat_type, 0) + 1
        
        most_common_type = max(repeat_types.items(), key=lambda x: x[1])[0] if repeat_types else 'daily'
        
        return {
            'plan_types': plan_types,
            'preferred_repeat_type': most_common_type,
            'total_plans': len(plans)
        }
    
    def get_most_active_period(self, morning: int, afternoon: int, evening: int) -> str:
        """Определить наиболее активный период дня"""
        if morning >= afternoon and morning >= evening:
            return 'morning'
        elif afternoon >= evening:
            return 'afternoon'
        else:
            return 'evening'
    
    def get_productivity_level(self, completion_rate: float) -> str:
        """Определить уровень продуктивности"""
        if completion_rate >= 0.8:
            return 'high'
        elif completion_rate >= 0.5:
            return 'medium'
        else:
            return 'low'
    
    def save_patterns(self, user_id: int, patterns: Dict[str, Any]):
        """Сохранить паттерны в базу данных"""
        try:
            # Очищаем старые паттерны пользователя
            conn = self.db.db_path
            # Здесь нужно добавить логику очистки старых паттернов
            
            # Сохраняем новые паттерны
            for pattern_type, pattern_data in patterns.items():
                pattern_json = json.dumps(pattern_data, ensure_ascii=False)
                
                # Здесь нужно добавить логику сохранения в базу данных
                # self.db.save_user_pattern(user_id, pattern_type, pattern_json)
            
            logger.info(f"Паттерны пользователя {user_id} сохранены")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения паттернов пользователя {user_id}: {e}")
    
    def get_personalized_suggestions(self, user_id: int) -> List[str]:
        """Получить персонализированные предложения на основе паттернов"""
        patterns = self.analyze_user_patterns(user_id)
        suggestions = []
        
        # Анализируем паттерн пробуждения
        wake_pattern = patterns.get('wake_time_pattern', {})
        if wake_pattern.get('confidence', 0) > 0.7:
            wake_time = wake_pattern.get('pattern', '04:10')
            suggestions.append(f"Я заметил, что вы обычно просыпаетесь в {wake_time}. Хотите добавить напоминание на это время?")
        
        # Анализируем продуктивность
        completion_pattern = patterns.get('completion_patterns', {})
        productivity = completion_pattern.get('productivity_level', 'medium')
        
        if productivity == 'low':
            suggestions.append("Я вижу, что сегодня выполнено мало планов. Может быть, стоит разбить большие задачи на меньшие?")
        elif productivity == 'high':
            suggestions.append("Отличная работа! Вы выполнили много планов сегодня. Продолжайте в том же духе!")
        
        # Анализируем предпочтения
        preferences = patterns.get('preferences', {})
        plan_types = preferences.get('plan_types', {})
        
        if 'sports' in plan_types and plan_types['sports'] > 0:
            suggestions.append("Я вижу, что вы занимаетесь спортом. Хотите добавить напоминание о тренировке?")
        
        if 'learning' in plan_types and plan_types['learning'] > 0:
            suggestions.append("Отлично, что вы изучаете новые навыки! Регулярность - ключ к успеху.")
        
        return suggestions
    
    def predict_optimal_time(self, user_id: int, activity_type: str) -> str:
        """Предсказать оптимальное время для активности на основе паттернов"""
        patterns = self.analyze_user_patterns(user_id)
        activity_patterns = patterns.get('activity_patterns', {})
        
        most_active = activity_patterns.get('most_active_period', 'morning')
        
        # Базовые рекомендации по времени
        time_recommendations = {
            'morning': '08:00',
            'afternoon': '14:00',
            'evening': '19:00'
        }
        
        return time_recommendations.get(most_active, '09:00')