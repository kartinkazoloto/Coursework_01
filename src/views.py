import json
#API
from datetime import datetime
# import logging
# import pandas as pd


def get_greeting_by_time(input_time: str) -> str:
    """Приветствие"""
    try:
        dt = datetime.strptime(input_time, "%Y-%m-%d %H:%M:%S")
        hour = dt.hour
        if 5 <= hour < 12:
            greeting = "Доброе утро"
        elif 12 <= hour < 17:
            greeting = "Добрый день"
        elif 17 <= hour < 23:
            greeting = "Добрый вечер"
        else:
            greeting = "Доброй ночи"
        response = {
            "greeting": greeting
        }
        return json.dumps(response, ensure_ascii=False)
    except ValueError as e:
        raise ValueError(f"Неверный формат даты и времени: {input_time}. Ожидается 'YYYY-MM-DD HH:MM:SS'.") from e


# xls = read_xlsx("data/operations.xlsx")

