import json
import os
from datetime import datetime
from pathlib import Path

import logging
import pandas as pd
log_path = Path(__file__).parent / "../logs/log_utils.log"
log_path.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(str(log_path), mode="w")
file_formatter = logging.Formatter("%(asctime)s - %(filename)s - %(levelname)s - %(message)s")
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)
logger.setLevel(logging.DEBUG)


def parse_datetime(input_str: str | datetime) -> tuple[str, str]:
    try:
        if isinstance(input_str, datetime):
            dt = input_str
        else:
            dt = datetime.strptime(input_str, "%Y-%m-%d %H:%M:%S")
        end_date = dt.strftime("%d.%m.%Y %H:%M:%S")
        start_date = f"01.{dt.month:02d}.{dt.year} 00:00:00"
        return start_date, end_date
    except ValueError as e:
        logger.error("Неверный формат даты и времени")
        raise ValueError(f"Неверный формат даты и времени: {input_str}. Ожидается 'YYYY-MM-DD HH:MM:SS'.") from e


def read_xlsx(path_file: str) -> pd.DataFrame:
    """Чтение файла excel"""
    df = pd.read_excel(path_file)
    logger.info("Чтение файла прошло успешно")
    return df


def filtered_df_to_period(df: pd.DataFrame, start_date: str, end_date: str) -> pd.DataFrame:
    """Фильтр датафрейма по диапазону дат"""
    start_date = pd.to_datetime(start_date, dayfirst=True)
    end_date = pd.to_datetime(end_date, dayfirst=True)
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True, errors='coerce')

    filtered_df = df.loc[(df['Дата операции'] >= start_date) & (df['Дата операции'] <= end_date)]
    return filtered_df


def create_json(data:dict, path_file):
    """Создание JSON-ответа"""

    with open(path_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


