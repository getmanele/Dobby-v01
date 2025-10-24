import re
from datetime import datetime, time
from typing import Optional, List, Dict

def validate_time_format(time_str: str) -> bool:
    """Проверка формата времени ЧЧ:ММ"""
    try:
        datetime.strptime(time_str, '%H:%M')
        return True
    except ValueError:
        return False

def parse_time(time_str: str) -> Optional[time]:
    """Парсинг времени из строки"""
    try:
        return datetime.strptime(time_str, '%H:%M').time()
    except ValueError:
        return None

def format_time_display(time_str: str) -> str:
    """Форматирование времени для отображения"""
    if not time_str:
        return "Не указано"
    
    try:
        time_obj = datetime.strptime(time_str, '%H:%M').time()
        return time_obj.strftime('%H:%M')
    except ValueError:
        return time_str

def get_frequency_display(frequency: str) -> str:
    """Получение отображаемого названия частоты"""
    frequency_map = {
        'daily': '📅 Каждый день',
        'weekly': '📆 Раз в неделю',
        'monthly': '📊 Раз в месяц'
    }
    return frequency_map.get(frequency, frequency)

def get_plan_type_display(plan_type: str) -> str:
    """Получение отображаемого названия типа плана"""
    type_map = {
        'plan_type_morning': '🌅 Утренние дела',
        'plan_type_exercise': '🏃 Физические упражнения',
        'plan_type_study': '📚 Обучение',
        'plan_type_work': '💼 Работа',
        'plan_type_home': '🏠 Домашние дела',
        'plan_type_other': '🎯 Другое'
    }
    return type_map.get(plan_type, plan_type)

def format_plan_display(plan: Dict) -> str:
    """Форматирование плана для отображения"""
    status = "✅" if plan['is_completed'] else "⏰"
    time_str = f" в {format_time_display(plan['time'])}" if plan['time'] else ""
    frequency_str = f" ({get_frequency_display(plan['frequency'])})" if plan['frequency'] != 'daily' else ""
    
    return f"{status} {plan['name']}{time_str}{frequency_str}"

def get_current_time() -> str:
    """Получение текущего времени в формате ЧЧ:ММ"""
    return datetime.now().strftime('%H:%M')

def get_greeting() -> str:
    """Получение приветствия в зависимости от времени"""
    current_hour = datetime.now().hour
    
    if 5 <= current_hour < 12:
        return "🌅 Доброе утро"
    elif 12 <= current_hour < 17:
        return "☀️ Добрый день"
    elif 17 <= current_hour < 22:
        return "🌆 Добрый вечер"
    else:
        return "🌙 Доброй ночи"

def calculate_completion_rate(plans: List[Dict]) -> float:
    """Расчет процента выполнения планов"""
    if not plans:
        return 0.0
    
    completed = len([p for p in plans if p['is_completed']])
    return (completed / len(plans)) * 100

def get_motivational_message(completion_rate: float) -> str:
    """Получение мотивационного сообщения на основе процента выполнения"""
    if completion_rate >= 90:
        return "🔥 Отличная работа! Ты на вершине!"
    elif completion_rate >= 70:
        return "💪 Хорошая работа! Продолжай в том же духе!"
    elif completion_rate >= 50:
        return "👍 Неплохо! Есть куда расти!"
    elif completion_rate >= 30:
        return "🚀 Начни с малого, но будь последовательным!"
    else:
        return "💡 Каждый день - новая возможность стать лучше!"

def format_statistics(plans: List[Dict]) -> str:
    """Форматирование статистики планов"""
    if not plans:
        return "📊 Пока нет данных для статистики"
    
    total = len(plans)
    completed = len([p for p in plans if p['is_completed']])
    completion_rate = calculate_completion_rate(plans)
    
    # Статистика по частоте
    freq_stats = {}
    for plan in plans:
        freq = plan['frequency']
        if freq not in freq_stats:
            freq_stats[freq] = {'total': 0, 'completed': 0}
        freq_stats[freq]['total'] += 1
        if plan['is_completed']:
            freq_stats[freq]['completed'] += 1
    
    text = f"""
📊 Статистика выполнения

📈 Общая статистика:
• Всего планов: {total}
• Выполнено: {completed}
• Процент выполнения: {completion_rate:.1f}%

{get_motivational_message(completion_rate)}

📅 По частоте:
"""
    
    for freq, stats in freq_stats.items():
        rate = (stats['completed'] / stats['total'] * 100) if stats['total'] > 0 else 0
        freq_name = get_frequency_display(freq)
        text += f"• {freq_name}: {stats['completed']}/{stats['total']} ({rate:.1f}%)\n"
    
    return text

def sanitize_input(text: str) -> str:
    """Очистка пользовательского ввода"""
    # Удаляем лишние пробелы и переносы строк
    text = re.sub(r'\s+', ' ', text.strip())
    # Ограничиваем длину
    if len(text) > 200:
        text = text[:200] + "..."
    return text

def is_valid_plan_name(name: str) -> bool:
    """Проверка валидности названия плана"""
    if not name or len(name.strip()) < 2:
        return False
    if len(name) > 100:
        return False
    return True