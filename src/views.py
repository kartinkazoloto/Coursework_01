import json
import os
from datetime import datetime
import logging
import pandas as pd
from src.utils import (get_greeting_by_time, read_xlsx, parse_datetime, filtered_df_to_period,
                       get_total_spent, get_top_5_transactions, get_currency, create_json, get_value_stocks)

PATH_TO_FILE = os.path.join("..", "data", "operations.xlsx")

# 1. Приветствие
# 2. по каждой карте xls = read_xlsx("data/operations.xlsx") -> df, data_dict
# filtered_df_to_period(df, start_date, end_date) -> filtered_df
# get_total_spent(filtered_df) -> result {"cards": result}
# 3. Топ-5 get_top_5_transactions(filtered_df) -> result {"top_transactions": result}
# 4. курс валют get_currency(end_date)-> {"currency_rates": currency_rates}

if __name__ == '__main__':
    print("Введите дату в формате YYYY-MM-DD HH:MM:SS: ")
    end_date = input()

    greeting = get_greeting_by_time(end_date)

    xls = read_xlsx(PATH_TO_FILE)

    start_date, end_date = parse_datetime(end_date)

    filtered_df = filtered_df_to_period(xls, start_date, end_date)

    last_digits = get_total_spent(filtered_df)

    top_5 = get_top_5_transactions(filtered_df)

    currency_rates = get_currency(end_date)

    stock_prices = get_value_stocks(end_date)

    data = {"greeting": greeting,
            "cards": last_digits,
            "top_transactions": top_5,
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
            }

    create_json(data)
    print("JSON успешно сохранён в ../data/data.json")




