"""
Скрипт для авторизации в Telegram API
Запустите этот скрипт один раз перед использованием бота
"""

import sys
import configparser
from pathlib import Path
from telethon.sync import TelegramClient

sys.path.insert(0, str(Path(__file__).parent))

def load_config():
    config_path = Path(__file__).parent / 'config' / 'config.ini'
    
    if not config_path.exists():
        print("Файл config/config.ini не найден")
        sys.exit(1)
    
    config = configparser.ConfigParser()
    config.read(config_path)
    
    api_id = config.get('telegram', 'api_id')
    api_hash = config.get('telegram', 'api_hash')
    
    if api_id == 'YOUR_API_ID' or api_hash == 'YOUR_API_HASH':
        print("Ошибка: Необходимо указать реальные API credentials в config/config.ini")
        sys.exit(1)
    
    try:
        api_id_int = int(api_id)
    except ValueError:
        print(f"Ошибка: api_id должен быть числом, получено: {api_id}")
        sys.exit(1)
    
    return api_id_int, api_hash

def main():
    print("Авторизация в Telegram API")
    print("=" * 50)
    
    api_id, api_hash = load_config()
    
    client = TelegramClient('session', api_id, api_hash)
    
    print("\nПодключение к Telegram")
    client.connect()
    
    if not client.is_user_authorized():
        print("\nНеобходима авторизация.")
        phone = input("Введите номер телефона (международный формат, например +79991234567): ")
        client.send_code_request(phone)
        print("Код отправлен в Telegram. Проверьте приложение Telegram")
        
        code = input("Введите код подтверждения из Telegram: ")
        try:
            client.sign_in(phone, code)
            print("Авторизация успешна!")
        except Exception as e:
            error_str = str(e).lower()
            if "two-step" in error_str or "password" in error_str or "2fa" in error_str:
                print("Требуется пароль двухфакторной аутентификации")
                password = input("Введите пароль двухфакторной аутентификации: ")
                try:
                    client.sign_in(password=password)
                    print("Авторизация успешна!")
                except Exception as e2:
                    print(f"Ошибка авторизации: {e2}")
                    sys.exit(1)
            else:
                print(f"Ошибка авторизации: {e}")
                print("\nПопробуйте еще раз. Убедитесь, что:")
                print("1. Номер телефона введен правильно (международный формат)")
                print("2. Код подтверждения введен правильно")
                sys.exit(1)
    else:
        print("Уже авторизован!")
    
    client.disconnect()
    print("\nАвторизация завершена. Теперь можно запускать бота")

if __name__ == "__main__":
    main()