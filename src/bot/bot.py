"""
Telegram бот для управления парсингом каналов
"""

import os
import configparser
from datetime import datetime
from typing import Dict, Optional
import pandas as pd
import asyncio
from concurrent.futures import ThreadPoolExecutor

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

from src.parser.channel_parser import ChannelParser
from src.utils.excel_exporter import save_to_excel
from src.utils.data_processor import calculate_summary_stats, calculate_average_stats


class ParsingBot:
    """Класс для управления Telegram ботом"""
    
    def __init__(self, token: str, api_id: str, api_hash: str, request_delay: float = 0.1):
        """
        Инициализация бота.
        
        Args:
            token: Токен бота от BotFather
            api_id: API ID от Telegram
            api_hash: API Hash от Telegram
            request_delay: Задержка между запросами
        """
        self.token = token
        self.api_id = api_id
        self.api_hash = api_hash
        self.request_delay = request_delay
        self.user_sessions: Dict[int, Dict] = {}
        self.app = Application.builder().token(token).build()
        
        self._register_handlers()
    
    def _register_handlers(self):
        """Регистрирует обработчики команд и сообщений"""
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("parse", self.parse_command))
        self.app.add_handler(CallbackQueryHandler(self.button_callback))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        welcome_text = (
            "Добро пожаловать в бот для парсинга Telegram каналов\n\n"
            "Я помогу вам проанализировать показатели каналов:\n"
            "- Просмотры\n"
            "- Реакции\n"
            "- Комментарии\n"
            "- Пересылки\n"
            "- Engagement Rate\n\n"
            "Используйте /parse для начала парсинга или /help для справки"
        )
        await update.message.reply_text(welcome_text)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_text = (
            "Справка по командам:\n\n"
            "/start - Начать работу с ботом\n"
            "/parse - Начать парсинг канала\n"
            "/help - Показать эту справку\n\n"
            "Пример использования:\n"
            "1. Отправьте /parse\n"
            "2. Укажите username канала (например, @example)\n"
            "3. Выберите период парсинга\n"
            "4. Дождитесь завершения обработки\n"
            "5. Получите Excel файл с результатами"
        )
        await update.message.reply_text(help_text)
    
    async def parse_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /parse"""
        user_id = update.effective_user.id
        
        self.user_sessions[user_id] = {
            'state': 'waiting_channel',
            'channel': None,
            'start_date': None,
            'end_date': None
        }
        
        await update.message.reply_text(
            "Введите username канала для парсинга (например, @example_channel):"
        )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        user_id = update.effective_user.id
        text = update.message.text
        
        if user_id not in self.user_sessions:
            await update.message.reply_text(
                "Используйте /parse для начала парсинга"
            )
            return
        
        session = self.user_sessions[user_id]
        
        if session['state'] == 'waiting_channel':
            text = text.strip()
            if text.startswith('t.me/'):
                text = '@' + text.replace('t.me/', '').lstrip('/')
            elif text.startswith('https://t.me/'):
                text = '@' + text.replace('https://t.me/', '').lstrip('/')
            elif not text.startswith('@'):
                text = '@' + text.lstrip('@')
            
            session['channel'] = text
            session['state'] = 'waiting_period'
            
            keyboard = [
                [
                    InlineKeyboardButton("Последний месяц", callback_data="period_month"),
                    InlineKeyboardButton("Последние 3 месяца", callback_data="period_3months"),
                ],
                [
                    InlineKeyboardButton("Последние 6 месяцев", callback_data="period_6months"),
                    InlineKeyboardButton("Последний год", callback_data="period_year"),
                ],
                [
                    InlineKeyboardButton("Указать вручную", callback_data="period_custom"),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                f"Канал: {text}\n\n"
                "Выберите период для парсинга:",
                reply_markup=reply_markup
            )
        
        elif session['state'] == 'waiting_custom_date':
            try:
                date = datetime.strptime(text, "%d.%m.%Y")
                if session['start_date'] is None:
                    session['start_date'] = date
                    await update.message.reply_text(
                        f"Начальная дата: {date.strftime('%d.%m.%Y')}\n"
                        "Введите конечную дату (ДД.ММ.ГГГГ):"
                    )
                else:
                    session['end_date'] = date.replace(hour=23, minute=59, second=59)
                    session['state'] = 'ready'
                    await self._start_parsing(update, context, user_id)
            except ValueError:
                await update.message.reply_text(
                    "Неверный формат даты. Используйте ДД.ММ.ГГГГ (например, 01.01.2025)"
                )
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на кнопки."""
        query = update.callback_query
        await query.answer()
        
        user_id = update.effective_user.id
        
        if user_id not in self.user_sessions:
            return
        
        session = self.user_sessions[user_id]
        
        if query.data.startswith("period_"):
            period_type = query.data.replace("period_", "")
            
            if period_type == "custom":
                session['state'] = 'waiting_custom_date'
                await query.edit_message_text(
                    "Введите начальную дату в формате ДД.ММ.ГГГГ (например, 01.01.2025):"
                )
                return
            
            now = datetime.now()
            periods = {
                'month': 1,
                '3months': 3,
                '6months': 6,
                'year': 12
            }
            
            months = periods.get(period_type, 1)
            
            start_year = now.year
            start_month = now.month - months + 1
            
            if start_month <= 0:
                start_month += 12
                start_year -= 1
            
            session['start_date'] = datetime(start_year, start_month, 1, 0, 0, 0)
            session['end_date'] = now
            session['state'] = 'ready'
            
            await query.edit_message_text(
                f"Период установлен: {session['start_date'].strftime('%d.%m.%Y')} - "
                f"{session['end_date'].strftime('%d.%m.%Y')}\n\n"
                "Начинаю парсинг"
            )
            
            await self._start_parsing(update, context, user_id)
    
    async def _start_parsing(self, update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int):
        """Запускает процесс парсинга"""
        session = self.user_sessions[user_id]
        channel = session['channel']
        start_date = session['start_date']
        end_date = session['end_date']
        
        try:
            if update.callback_query:
                chat_id = update.callback_query.message.chat.id
            else:
                chat_id = update.effective_chat.id
            
            status_message = await context.bot.send_message(
                chat_id=chat_id,
                text=f"Парсинг канала {channel}\nЭто может занять некоторое время"
            )
            
            def run_parser():
                import asyncio
                import traceback
                try:
                    asyncio.get_event_loop()
                except RuntimeError:
                    asyncio.set_event_loop(asyncio.new_event_loop())
                
                try:
                    with ChannelParser(
                        self.api_id,
                        self.api_hash,
                        request_delay=self.request_delay
                    ) as parser:
                        return parser.parse_channel(channel, start_date, end_date)
                except Exception as e:
                    error_details = traceback.format_exc()
                    print(f"ОШИБКА В ПАРСЕРЕ: {e}")
                    print(f"ДЕТАЛИ: {error_details}")
                    raise
            
            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor() as executor:
                messages = await loop.run_in_executor(executor, run_parser)
            
            if not messages:
                await status_message.edit_text(
                    "Не удалось получить данные из канала"
                    "Проверьте правильность username и доступность канала"
                )
                del self.user_sessions[user_id]
                return
            
            df = pd.DataFrame(messages)
            df = df.sort_values(by='Дата', ascending=False).reset_index(drop=True)
            
            numeric_columns = [
                'Просмотры', 'Реакции', 'Всего (+)', 'Всего (-)', 'Всего',
                'Комменты', 'Пересылки', 'ER%'
            ]
            for col in numeric_columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            if 'Платные' in df.columns:
                df['Платные'] = df['Платные'].apply(lambda x: 0 if isinstance(x, str) and not x.strip().isdigit() else pd.to_numeric(x, errors='coerce')).fillna(0)
            
            summary = calculate_summary_stats(messages)
            average = calculate_average_stats(messages)
            
            summary_df = pd.DataFrame([summary], columns=df.columns)
            average_df = pd.DataFrame([average], columns=df.columns)
            df = pd.concat([summary_df, average_df, df], ignore_index=True)
            
            filename = f"{channel.lstrip('@')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            file_path = save_to_excel(
                df, filename, channel, start_date, end_date
            )
            
            await status_message.edit_text(
                f"Парсинг завершён\n"
                f"Обработано постов: {len(messages)}\n"
                f"Файл готов к скачиванию"
            )
            
            with open(file_path, 'rb') as file:
                await context.bot.send_document(
                    chat_id=chat_id,
                    document=file,
                    filename=filename,
                    caption=f"Результаты парсинга канала {channel}"
                )
            
            del self.user_sessions[user_id]
            
        except Exception as e:
            error_msg = f"Произошла ошибка при парсинге: {str(e)}"
            await context.bot.send_message(
                chat_id=chat_id,
                text=error_msg
            )
            if user_id in self.user_sessions:
                del self.user_sessions[user_id]
    
    def run(self):
        """Запускает бота"""
        print("Бот запущен")
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)