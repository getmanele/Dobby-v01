"""
Предустановленные планы для быстрого добавления
"""

PRESET_PLANS = {
    'morning': [
        {
            'name': 'Почистить зубы',
            'time': '04:20',
            'frequency': 'daily',
            'description': 'Утренняя гигиена'
        },
        {
            'name': 'Умыться',
            'time': '04:25',
            'frequency': 'daily',
            'description': 'Утреннее умывание'
        },
        {
            'name': 'Утренняя зарядка',
            'time': '04:30',
            'frequency': 'daily',
            'description': '10 минут легких упражнений'
        },
        {
            'name': 'Медитация',
            'time': '04:40',
            'frequency': 'daily',
            'description': '5 минут медитации'
        }
    ],
    'exercise': [
        {
            'name': 'Отжимания 50 раз',
            'time': '17:00',
            'frequency': 'daily',
            'description': 'Силовая тренировка'
        },
        {
            'name': 'Приседания 30 раз',
            'time': '17:05',
            'frequency': 'daily',
            'description': 'Упражнения для ног'
        },
        {
            'name': 'Планка 1 минута',
            'time': '17:10',
            'frequency': 'daily',
            'description': 'Упражнение для корпуса'
        },
        {
            'name': 'Вечерняя прогулка',
            'time': '19:00',
            'frequency': 'daily',
            'description': '30 минут на свежем воздухе'
        }
    ],
    'study': [
        {
            'name': 'Урок польского 10 минут',
            'time': '18:00',
            'frequency': 'daily',
            'description': 'Изучение польского языка'
        },
        {
            'name': 'Чтение книги',
            'time': '20:00',
            'frequency': 'daily',
            'description': '30 минут чтения'
        },
        {
            'name': 'Планирование недели',
            'time': '21:00',
            'frequency': 'weekly',
            'description': 'Планирование задач на неделю'
        },
        {
            'name': 'Анализ прогресса',
            'time': '21:00',
            'frequency': 'monthly',
            'description': 'Месячный анализ достижений'
        }
    ],
    'work': [
        {
            'name': 'Проверка почты',
            'time': '09:00',
            'frequency': 'daily',
            'description': 'Утренняя проверка email'
        },
        {
            'name': 'Планирование дня',
            'time': '09:15',
            'frequency': 'daily',
            'description': 'Составление плана на день'
        },
        {
            'name': 'Обеденный перерыв',
            'time': '13:00',
            'frequency': 'daily',
            'description': '1 час на обед и отдых'
        },
        {
            'name': 'Подведение итогов дня',
            'time': '18:00',
            'frequency': 'daily',
            'description': 'Анализ выполненной работы'
        }
    ],
    'home': [
        {
            'name': 'Уборка комнаты',
            'time': '19:30',
            'frequency': 'daily',
            'description': '15 минут наведения порядка'
        },
        {
            'name': 'Приготовление еды',
            'time': '20:30',
            'frequency': 'daily',
            'description': 'Приготовление ужина'
        },
        {
            'name': 'Стирка',
            'time': '21:00',
            'frequency': 'weekly',
            'description': 'Стирка белья'
        },
        {
            'name': 'Генеральная уборка',
            'time': '10:00',
            'frequency': 'monthly',
            'description': 'Полная уборка квартиры'
        }
    ]
}

def get_preset_plans(category: str) -> list:
    """Получить предустановленные планы по категории"""
    return PRESET_PLANS.get(category, [])

def get_all_categories() -> list:
    """Получить все доступные категории"""
    return list(PRESET_PLANS.keys())

def get_category_display_name(category: str) -> str:
    """Получить отображаемое название категории"""
    names = {
        'morning': '🌅 Утренние дела',
        'exercise': '🏃 Физические упражнения',
        'study': '📚 Обучение',
        'work': '💼 Работа',
        'home': '🏠 Домашние дела'
    }
    return names.get(category, category)