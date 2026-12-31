"""
Модуль для обработки данных из Telegram каналов
"""

from typing import List, Dict, Tuple, Optional
from telethon.tl.types import ReactionEmoji, ReactionCustomEmoji, MessageMediaPhoto

try:
    from telethon.tl.types import ReactionPaid
except ImportError:
    ReactionPaid = None

POSITIVE_EMOJIS = {
    '👍', '❤', '🔥', '😊', '😂', '🥰', '👏', '⚡', '❤‍🔥', 
    '🫡', '🤗', '😍', '👌', '😁', '💯', '🙏', '🤩', '🏆', '🎉'
}

NEGATIVE_EMOJIS = {'🤡', '👎', '💩', '🥱'}


def process_reactions(reactions) -> Tuple[List[str], List[str], List[str], List[str], int]:
    """
    Обрабатывает реакции и возвращает списки положительных, отрицательных, 
    нейтральных и платных реакций.
    
    Args:
        reactions: Объект реакций из Telegram API
        
    Returns:
        Tuple содержащий:
        - positive: список положительных реакций
        - negative: список отрицательных реакций
        - neutral: список нейтральных реакций
        - paid: список платных реакций
        - total: общее количество реакций
    """
    positive = []
    negative = []
    neutral = []
    paid = []
    total = 0
    
    if reactions:
        for reaction in reactions.results:
            try:
                count = max(0, int(reaction.count or 0))
            except (ValueError, TypeError, OverflowError):
                count = 0
            total += count
                
            if isinstance(reaction.reaction, ReactionEmoji):
                emoticon = reaction.reaction.emoticon
                if emoticon in POSITIVE_EMOJIS:
                    positive.append(f"{emoticon} {count}")
                elif emoticon in NEGATIVE_EMOJIS:
                    negative.append(f"{emoticon} {count}")
                else:
                    neutral.append(f"{emoticon} {count}")
            elif ReactionPaid and isinstance(reaction.reaction, ReactionPaid):
                paid.append(f"{count}")
            elif isinstance(reaction.reaction, ReactionCustomEmoji):
                neutral.append(f"? {count}")
        
    return positive, negative, neutral, paid, int(total) if total else 0


def calculate_engagement_rate(
    views, reactions, comments, forwards, paid_reactions=0
) -> Optional[float]:
    """Events per 100 views. Paid reactions are already part of reactions.

    Keep the fifth argument for existing callers reporting the paid subset.
    """
    try:
        denominator = int(views or 0)
        counts = [int(value or 0) for value in (reactions, comments, forwards)]
    except (TypeError, ValueError, OverflowError):
        return None
    if denominator <= 0 or min(counts) < 0:
        return None
    return round(100 * sum(counts) / denominator, 2)


def determine_post_type(message) -> str:
    """
    Определяет тип поста на основе его содержимого
    
    Args:
        message: Объект сообщения из Telegram API
        
    Returns:
        Строка с типом поста: 'Опрос', 'Текст', 'Фото', 'Альбом', 'Другое'
    """
    if message.poll:
        return 'Опрос'
    elif message.text:
        return 'Текст'
    elif isinstance(message.media, MessageMediaPhoto):
        return 'Фото'
    else:
        return 'Другое'


def calculate_summary_stats(messages: List[Dict]) -> Dict:
    """
    Вычисляет итоговую статистику по всем сообщениям
    
    Args:
        messages: Список словарей с данными сообщений
        
    Returns:
        Словарь с итоговыми показателями
    """
    if not messages:
        return {}
    
    measurable = [m for m in messages if (m.get("Просмотры") or 0) > 0]
    pooled = calculate_engagement_rate(*[
        sum(m.get(key, 0) or 0 for m in measurable)
        for key in ("Просмотры", "Реакции", "Комменты", "Пересылки")
    ])
    
    summary = {
        'Тип': '',
        'Дата': 'Итого',
        'Текст': f'Количество постов: {len(messages)}',
        'Длина': sum(m.get('Длина', 0) for m in messages),
        'Ссылка': '',
        'Просмотры': sum(m.get('Просмотры', 0) for m in messages),
        'Реакции': sum(m.get('Реакции', 0) for m in messages),
        'Позитивные': '',
        'Всего (+)': sum(m.get('Всего (+)', 0) for m in messages),
        'Негативные': '',
        'Всего (-)': sum(m.get('Всего (-)', 0) for m in messages),
        'Неопределённые': '',
        'Всего': sum(m.get('Всего', 0) for m in messages),
        'Платные': sum(int(p) for m in messages for p in str(m.get('Платные', '0')).split() if p.strip().isdigit()),
        'Комменты': sum(m.get('Комменты', 0) for m in messages),
        'Пересылки': sum(m.get('Пересылки', 0) for m in messages),
        'ER%': pooled
    }
    
    return summary


def calculate_average_stats(messages: List[Dict]) -> Dict:
    """
    Вычисляет средние значения метрик по всем сообщениям
    
    Args:
        messages: Список словарей с данными сообщений
        
    Returns:
        Словарь со средними показателями
    """
    if not messages:
        return {}
    
    numeric_fields = {
        'Длина': 'Длина',
        'Просмотры': 'Просмотры',
        'Реакции': 'Реакции',
        'Всего (+)': 'Всего (+)',
        'Всего (-)': 'Всего (-)',
        'Всего': 'Всего',
        'Платные': 'Платные',
        'Комменты': 'Комменты',
        'Пересылки': 'Пересылки',
        'ER%': 'ER%'
    }
    
    average = {
        'Тип': '',
        'Дата': 'В среднем на пост',
        'Текст': '',
        'Ссылка': '',
        'Позитивные': '',
        'Негативные': '',
        'Неопределённые': ''
    }
    
    for field, key in numeric_fields.items():
        if field == "ER%":
            rates = [m["ER%"] for m in messages if m.get("ER%") is not None
                     and (m.get("Просмотры") or 0) > 0]
            average[field] = round(sum(rates) / len(rates), 2) if rates else None
        elif field == 'Платные':
            paid_values = []
            for m in messages:
                paid_str = str(m.get('Платные', '0'))
                paid_sum = sum(int(p) for p in paid_str.split() if p.strip().isdigit())
                paid_values.append(paid_sum)
            if paid_values:
                average[field] = round(sum(paid_values) / len(paid_values), 2)
            else:
                average[field] = 0
        else:
            values = []
            for m in messages:
                val = m.get(key, 0)
                try:
                    if isinstance(val, (int, float)):
                        values.append(float(val))
                    elif isinstance(val, str) and val.strip().isdigit():
                        values.append(float(val))
                except (ValueError, TypeError):
                    pass
            if values:
                if field == 'Длина':
                    text_lengths = [v for v in values if v > 0]
                    average[field] = round(sum(text_lengths) / len(text_lengths), 2) if text_lengths else 0
                else:
                    average[field] = round(sum(values) / len(values), 2)
            else:
                average[field] = 0
    
    return average
