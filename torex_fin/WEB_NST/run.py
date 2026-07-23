#!/usr/bin/env python
import sys
import os
from pathlib import Path

# Добавляем корень проекта в PATH
sys.path.insert(0, str(Path(__file__).parent))

from app import create_app
from config import Config

app = create_app()

if __name__ == '__main__':
    Config.ensure_directories()
    Config.validate()
    
    print(f"\n{'='*50}")
    print(f"WEB NST Server Starting...")
    print(f"Port: {Config.PORT}")
    print(f"Debug: {Config.DEBUG}")
    print(f"Database: {Config.DATABASE}")
    print(f"{'='*50}\n")
    
    app.run(
        debug=Config.DEBUG,
        host='0.0.0.0',
        port=Config.PORT
    )