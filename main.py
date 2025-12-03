"""
Главный файл для запуска Telegram бота парсера
"""

import os
import sys
import configparser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.bot.bot import ParsingBot


def load_config() -> dict:
    """
    Загружает конфигурацию из файла config.ini
    
    Returns:
        Словарь с конфигурацией
    """
    config_path = Path(__file__).parent / 'config' / 'config.ini'
    
    if not config_path.exists():
        print("Файл config/config.ini не найден!")
        print("Создайте файл на основе config/config.example.ini")
        sys.exit(1)
    
    config = configparser.ConfigParser()
    config.read(config_path)
    
    required_params = {
        'telegram': ['api_id', 'api_hash'],
        'bot': ['token'],
        'parser': ['request_delay']
    }
    
    for section, params in required_params.items():
        if section not in config:
            print(f"Секция [{section}] не найдена в config.ini")
            sys.exit(1)
        
        for param in params:
            if param not in config[section]:
                print(f"Параметр {param} не найден в секции [{section}]")
                sys.exit(1)
    
    api_id = config.get('telegram', 'api_id')
    api_hash = config.get('telegram', 'api_hash')
    token = config.get('bot', 'token')
    
    if api_id == 'YOUR_API_ID' or api_hash == 'YOUR_API_HASH':
        print("Ошибка: Необходимо указать реальные API credentials в config/config.ini")
        print("Получите их на https://my.telegram.org/auth?to=apps")
        sys.exit(1)
    
    if token == 'YOUR_BOT_TOKEN':
        print("Ошибка: Необходимо указать токен бота в config/config.ini")
        sys.exit(1)
    
    try:
        api_id_int = int(api_id)
    except ValueError:
        print(f"Ошибка: api_id должен быть числом, получено: {api_id}")
        sys.exit(1)
    
    return {
        'api_id': api_id_int,
        'api_hash': api_hash,
        'token': token,
        'request_delay': config.getfloat('parser', 'request_delay', fallback=0.1)
    }


def main():
    """Главная функция."""
    print("Запуск Telegram Parser Bot...")
    print("=" * 50)
    
    try:
        config = load_config()
        
        bot = ParsingBot(
            token=config['token'],
            api_id=config['api_id'],
            api_hash=config['api_hash'],
            request_delay=config['request_delay']
        )
        
        bot.run()
        
    except KeyboardInterrupt:
        print("\nБот остановлен пользователем.")
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()