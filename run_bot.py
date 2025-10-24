#!/usr/bin/env python3
"""
Простой скрипт для запуска ИИ-помощника
"""

import sys
import os

# Добавляем текущую директорию в путь Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from main import main
    if __name__ == "__main__":
        main()
except ImportError as e:
    print(f"Ошибка импорта: {e}")
    print("Убедитесь, что все зависимости установлены:")
    print("pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"Ошибка запуска: {e}")
    sys.exit(1)