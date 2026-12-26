# Telegram Channel Parser Bot

[Interactive study](https://danlikendy.github.io/parsing_bot_tg_project/) · The bot collects views, reactions, comments and forwards for channel reporting.

These two illustrative rates use views. They cannot be interpreted as percentages of unique subscribers.

Профессиональный бот для парсинга и анализа показателей Telegram каналов через API

## Возможности

- Парсинг метрик каналов (просмотры, реакции, комментарии, пересылки)
- Расчет Engagement Rate (ER%)
- Экспорт данных в Excel с форматированием
- Удобное управление через Telegram бота
- Поддержка альбомов и различных типов постов
- Асинхронная обработка данных

## Требования

- Python 3.8+
- Telegram API credentials (api_id, api_hash)
- Telegram Bot Token

## Установка

1. Клонируйте репозиторий:
```bash
git clone https://github.com/danlikendy/parsing_bot_tg_project.git
cd parsing_bot_tg_project
```

2. Создайте виртуальное окружение:
```bash
python -m venv venv
source venv/bin/activate
```

3. Установите зависимости:
```bash
pip install -r requirements.txt
```

4. Настройте конфигурацию:
```bash
cp config/config.example.ini config/config.ini
```

Откройте `config/config.ini` и замените:
- `YOUR_API_ID` на ваш API ID
- `YOUR_API_HASH` на ваш API Hash
- Токен бота уже указан (можно оставить или заменить)

## Получение API credentials

1. Перейдите на https://my.telegram.org/auth?to=apps
2. Введите номер телефона и код подтверждения
3. Выберите "API development tools"
4. Заполните форму и получите `api_id` и `api_hash`

## Авторизация

Перед первым использованием необходимо авторизоваться в Telegram API:

```bash
python auth.py
```

Скрипт запросит:
1. Номер телефона (международный формат, например +79991234567)
2. Код подтверждения из Telegram
3. Пароль двухфакторной аутентификации (если включена)

После успешной авторизации будет создан файл `session.session`, который будет использоваться для последующих запусков

## Использование

### Запуск бота

Windows:
```bash
run.bat
```

или
```bash
python main.py
```

Linux/Mac:
```bash
chmod +x run.sh
./run.sh
```

или
```bash
python3 main.py
```

### Команды бота

- `/start` - Начать работу с ботом
- `/parse` - Начать парсинг канала (бот запросит username)
- `/help` - Справка по командам

### Пример использования

1. Отправьте боту команду `/parse`
2. Введите username канала (например, `@example_channel` или просто `example_channel`)
3. Выберите период парсинга:
   - Последний месяц
   - Последние 3 месяца
   - Последние 6 месяцев
   - Последний год
   - Указать вручную (формат: ДД.ММ.ГГГГ)
4. Дождитесь завершения парсинга
5. Получите Excel файл с результатами

Результаты будут сохранены в папку `data/results/` и отправлены вам через бота

## Структура проекта

```
parsing_bot_tg_project/
├── config/
│   ├── config.example.ini
│   └── config.ini
├── src/
│   ├── bot/
│   │   └── bot.py
│   ├── parser/
│   │   └── channel_parser.py
│   └── utils/
│       ├── excel_exporter.py
│       └── data_processor.py
├── data/
│   └── results/
├── main.py
├── requirements.txt
└── README.md
```

## Формат выходных данных

Excel файл содержит:
- Информацию о канале и периоде
- Детальную статистику по каждому посту
- Итоговые показатели
- Средние значения метрик
- Engagement Rate для каждого поста

## Безопасность

- Никогда не коммитьте `config.ini` с реальными credentials
- Храните токены бота в безопасности
- Используйте `.env` файлы для production

## Лицензия

MIT License

## Автор

Tsygantsov Artem

## Вклад

Pull requests приветствуются! Для больших изменений сначала откройте issue для обсуждения