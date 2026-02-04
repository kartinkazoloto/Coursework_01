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


# 1. Приветствие
# 2. по каждой карте xls = read_xlsx("data/operations.xlsx") -> df, data_dict
# filtered_df_to_period(df, start_date, end_date) -> filtered_df
# get_total_spent(filtered_df) -> result {"cards": result}
# 3. Топ-5 get_top_5_transactions(filtered_df) -> result {"top_transactions": result}
# 4. курс валют get_currency(end_date)-> {"currency_rates": currency_rates}


