import sys
import os
from pathlib import Path

# Добавляем путь к проекту
sys.path.insert(0, '/home/alex/production/WEB_NST')

# Устанавливаем переменные окружения
os.environ['FLASK_ENV'] = 'production'
os.environ['DEBUG'] = 'False'

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()