"""
Модуль для экспорта данных в Excel с форматированием
"""

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment
from datetime import datetime
from typing import Optional
import os


def save_to_excel(
    df: pd.DataFrame,
    filename: str,
    channel_username: str,
    start_date: datetime,
    end_date: datetime,
    output_dir: str = "data/results"
) -> str:
    """
    Сохраняет DataFrame в Excel-файл с форматированием
    
    Args:
        df: DataFrame с данными
        filename: Имя файла для сохранения
        channel_username: Username канала
        start_date: Начальная дата периода
        end_date: Конечная дата периода
        output_dir: Директория для сохранения файла
        
    Returns:
        Полный путь к сохраненному файлу
    """
    os.makedirs(output_dir, exist_ok=True)
    
    summary_row = df[df['Дата'] == 'Итого']
    average_row = df[df['Дата'] == 'В среднем на пост']
    df = df[~df['Дата'].isin(['Итого', 'В среднем на пост'])]
    
    df = pd.concat([summary_row, average_row, df], ignore_index=True)
    
    full_path = os.path.join(output_dir, filename)
    
    df.to_excel(full_path, index=False)
    
    wb = load_workbook(full_path)
    ws = wb.active
    channel_name = channel_username.lstrip('@')
    info_text = (
        f"Данные из канала {channel_username} "
        f"(https://t.me/{channel_name}) "
        f"за период с {start_date.strftime('%Y-%m-%d %H:%M:%S')} "
        f"по {end_date.strftime('%Y-%m-%d %H:%M:%S')}"
    )
    
    ws.insert_rows(1)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(df.columns))
    ws.cell(row=1, column=1, value=info_text)
    
    info_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    info_font = Font(bold=True, size=12)
    info_alignment = Alignment(horizontal="center", vertical="center")
    
    for cell in ws[1]:
        cell.fill = info_fill
        cell.font = info_font
        cell.alignment = info_alignment
    
    column_widths = {
        'A': 10,
        'B': 20,
        'C': 30,
        'D': 8,
        'E': 15,
        'F': 13,
        'G': 11,
        'H': 17,
        'I': 11,
        'J': 17,
        'K': 11,
        'L': 20,
        'M': 11,
        'N': 13,
        'O': 14,
        'P': 15,
        'Q': 7,
    }
    
    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width
    
    header_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    for cell in ws[2]:
        cell.fill = header_fill
        cell.font = Font(bold=True)
    
    summary_fill = PatternFill(start_color="66FF66", end_color="66FF66", fill_type="solid")
    
    for cell in ws[3]:
        cell.fill = summary_fill
    
    for cell in ws[4]:
        cell.fill = summary_fill
    
    ws.freeze_panes = 'A5'
    
    wb.save(full_path)
    
    return full_path