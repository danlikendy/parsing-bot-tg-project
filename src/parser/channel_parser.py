"""
Модуль для парсинга данных из Telegram каналов
"""

import time
from typing import List, Dict, Optional
from datetime import datetime
from telethon.sync import TelegramClient
from telethon.tl.types import MessageMediaPhoto

from src.utils.data_processor import (
    process_reactions,
    calculate_engagement_rate,
    determine_post_type,
    calculate_summary_stats,
    calculate_average_stats
)


class ChannelParser:
    """Класс для парсинга данных из Telegram каналов"""
    
    def __init__(
        self,
        api_id: str,
        api_hash: str,
        session_name: str = 'session',
        request_delay: float = 0.1
    ):
        """
        Инициализация парсера.
        
        Args:
            api_id: API ID от Telegram
            api_hash: API Hash от Telegram
            session_name: Имя файла сессии
            request_delay: Задержка между запросами (секунды)
        """
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_name = session_name
        self.request_delay = request_delay
        self.client: Optional[TelegramClient] = None
    
    def __enter__(self):
        """Контекстный менеджер для входа"""
        self.client = TelegramClient(self.session_name, self.api_id, self.api_hash)
        self.client.connect()
        
        if not self.client.is_user_authorized():
            self.client.disconnect()
            raise RuntimeError(
                "Требуется авторизация. Запустите один раз: python auth.py\n"
                "Введите номер телефона и код из Telegram. После этого бот будет работать"
            )
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Контекстный менеджер для выхода"""
        if self.client:
            try:
                self.client.disconnect()
            except:
                pass
    
    def parse_channel(
        self,
        channel_username: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict]:
        """
        Парсит сообщения из канала за указанный период
        
        Args:
            channel_username: Username канала (например, @example)
            start_date: Начальная дата
            end_date: Конечная дата
            
        Returns:
            Список словарей с данными сообщений
        """
        if not self.client:
            raise RuntimeError("Parser not initialized. Use as context manager")
        
        messages = []
        albums = {}
        
        for message in self.client.iter_messages(channel_username, limit=None):
            message_date_naive = message.date.replace(tzinfo=None)
            
            if message_date_naive < start_date:
                break
            if message_date_naive > end_date:
                continue
            
            grouped_id = getattr(message, 'grouped_id', None)
            if grouped_id:
                if grouped_id not in albums:
                    albums[grouped_id] = []
                albums[grouped_id].append(message)
            else:
                message_data = self._process_single_message(
                    message, channel_username
                )
                if message_data:
                    messages.append(message_data)
            
            time.sleep(self.request_delay)
        for grouped_id, album_messages in albums.items():
            album_data = self._process_album(album_messages, channel_username)
            if album_data:
                messages.append(album_data)
        
        return messages
    
    def _process_single_message(self, message, channel_username: str) -> Optional[Dict]:
        """
        Обрабатывает одно сообщение
        
        Args:
            message: Объект сообщения
            channel_username: Username канала
            
        Returns:
            Словарь с данными сообщения или None
        """
        try:
            post_type = determine_post_type(message)
            message_link = (
                f"https://t.me/{channel_username.lstrip('@')}/{message.id}"
                if channel_username else 'Нет ссылки'
            )
            
            positive, negative, neutral, paid, total_reactions = process_reactions(
                message.reactions
            )
            
            try:
                views = int(message.views) if message.views else 0
            except (ValueError, TypeError):
                views = 0
                
            try:
                comments = int(message.replies.replies) if message.replies and message.replies.replies else 0
            except (ValueError, TypeError):
                comments = 0
                
            try:
                forwards = int(message.forwards) if message.forwards else 0
            except (ValueError, TypeError):
                forwards = 0
                
            try:
                total_reactions = int(total_reactions) if total_reactions else 0
            except (ValueError, TypeError):
                total_reactions = 0
                
            try:
                paid_reactions = sum(int(p) for p in paid if p and str(p).strip().isdigit())
            except (ValueError, TypeError):
                paid_reactions = 0
            
            er_percentage = calculate_engagement_rate(
                int(views), int(total_reactions), int(comments), int(forwards), int(paid_reactions)
            )
            
            return {
                'Тип': post_type,
                'Дата': message.date.replace(tzinfo=None),
                'Текст': message.text or '',
                'Длина': len(message.text or ''),
                'Ссылка': message_link,
                'Просмотры': views,
                'Реакции': total_reactions,
                'Позитивные': ' '.join(positive),
                'Всего (+)': sum(int(r.split(' ')[1]) for r in positive if len(r.split(' ')) > 1 and r.split(' ')[1].isdigit()) if positive else 0,
                'Негативные': ' '.join(negative),
                'Всего (-)': sum(int(r.split(' ')[1]) for r in negative if len(r.split(' ')) > 1 and r.split(' ')[1].isdigit()) if negative else 0,
                'Неопределённые': ' '.join(neutral),
                'Всего': sum(int(r.split(' ')[1]) for r in neutral if len(r.split(' ')) > 1 and r.split(' ')[1].isdigit()) if neutral else 0,
                'Платные': ' '.join(paid),
                'Комменты': comments,
                'Пересылки': forwards,
                'ER%': er_percentage
            }
        except Exception as e:
            print(f"Ошибка при обработке сообщения {message.id}: {e}")
            return None
    
    def _process_album(self, album_messages: List, channel_username: str) -> Optional[Dict]:
        """
        Обрабатывает альбом сообщений.
        
        Args:
            album_messages: Список сообщений в альбоме
            channel_username: Username канала
            
        Returns:
            Словарь с данными альбома или None
        """
        if not album_messages:
            return None
        
        try:
            first_message = album_messages[0]
            views = int(first_message.views) if first_message.views else 0
            
            positive = []
            negative = []
            neutral = []
            paid = []
            total_reactions = int(0)
            paid_reactions_total = int(0)
            
            for message in album_messages:
                p, n, neu, p_paid, total = process_reactions(message.reactions)
                positive.extend(p)
                negative.extend(n)
                neutral.extend(neu)
                paid.extend(p_paid)
                try:
                    total_val = int(total) if total else 0
                    total_reactions = int(total_reactions) + total_val
                except (ValueError, TypeError):
                    try:
                        total_reactions = int(total_reactions) + 0
                    except:
                        total_reactions = 0
                try:
                    paid_reactions_total += sum(int(p) for p in p_paid if p and str(p).strip().isdigit())
                except (ValueError, TypeError):
                    pass
            
            comments = sum(
                int(m.replies.replies) if m.replies else 0 for m in album_messages
            )
            forwards = sum(
                int(m.forwards) if m.forwards else 0 for m in album_messages
            )
            
            try:
                er_percentage = calculate_engagement_rate(
                    int(views), int(total_reactions), int(comments), int(forwards), int(paid_reactions_total)
                )
            except Exception as e:
                print(f"ОШИБКА В _process_album: {e}")
                print(f"views={views} (type: {type(views)})")
                print(f"total_reactions={total_reactions} (type: {type(total_reactions)})")
                print(f"comments={comments} (type: {type(comments)})")
                print(f"forwards={forwards} (type: {type(forwards)})")
                print(f"paid_reactions_total={paid_reactions_total} (type: {type(paid_reactions_total)})")
                import traceback
                traceback.print_exc()
                raise
            
            message_link = (
                f"https://t.me/{channel_username.lstrip('@')}/{first_message.id}"
                if channel_username else 'Нет ссылки'
            )
            
            return {
                'Тип': 'Альбом',
                'Дата': first_message.date.replace(tzinfo=None),
                'Текст': ' '.join(m.text or '' for m in album_messages),
                'Длина': sum(len(m.text or '') for m in album_messages),
                'Ссылка': message_link,
                'Просмотры': views,
                'Реакции': total_reactions,
                'Позитивные': ' '.join(positive),
                'Всего (+)': sum(int(r.split(' ')[1]) for r in positive if len(r.split(' ')) > 1 and r.split(' ')[1].isdigit()) if positive else 0,
                'Негативные': ' '.join(negative),
                'Всего (-)': sum(int(r.split(' ')[1]) for r in negative if len(r.split(' ')) > 1 and r.split(' ')[1].isdigit()) if negative else 0,
                'Неопределённые': ' '.join(neutral),
                'Всего': sum(int(r.split(' ')[1]) for r in neutral if len(r.split(' ')) > 1 and r.split(' ')[1].isdigit()) if neutral else 0,
                'Платные': ' '.join(paid),
                'Комменты': comments,
                'Пересылки': forwards,
                'ER%': er_percentage
            }
        except Exception as e:
            print(f"Ошибка при обработке альбома: {e}")
            return None