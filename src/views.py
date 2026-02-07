import json
import os
from datetime import datetime
import logging
import requests
import pandas as pd
from src.utils import (read_xlsx, parse_datetime, filtered_df_to_period, create_json)
from dotenv import load_dotenv

PATH_TO_FILE = os.path.join("..", "data", "operations.xlsx")
load_dotenv("../.env")
API_KEY_Apilayer = os.getenv("API_KEY")
API_KEY_twelvedata = os.getenv("API_KEY_stocks")


# 1. Приветствие
# 2. по каждой карте xls = read_xlsx("data/operations.xlsx") -> df, data_dict
# filtered_df_to_period(df, start_date, end_date) -> filtered_df
# get_total_spent(filtered_df) -> result {"cards": result}
# 3. Топ-5 get_top_5_transactions(filtered_df) -> result {"top_transactions": result}
# 4. курс валют get_currency(end_date)-> {"currency_rates": currency_rates}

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
        return greeting
    except ValueError as e:
        raise ValueError(f"Неверный формат даты и времени: {input_time}. Ожидается 'YYYY-MM-DD HH:MM:SS'.") from e


def get_total_spent(filtered_df: pd.DataFrame) -> list[dict]:
    """Сумма операций по карте за период"""
    filtered_df = filtered_df[filtered_df["Статус"].str.lower() != "failed"].copy()
    filtered_df = filtered_df.dropna(subset=['Номер карты'])
    filtered_df["Номер карты"] = filtered_df["Номер карты"].str.replace("*", "", regex=False).map(str)
    filtered_df["Сумма операции с округлением"] = filtered_df["Сумма операции с округлением"].map(float).fillna(0.00)
    filtered_df["Кэшбэк"] = filtered_df["Кэшбэк"].map(float).fillna(0.00)
    grouped = filtered_df.groupby("Номер карты").agg(
        {
            "Сумма операции с округлением": "sum",
            "Кэшбэк": "sum"
        }
    ).round(2).rename(columns={
        "Сумма операции с округлением": "total_spent",
        "Кэшбэк": "cashback",
        "Номер карты": "last_digits"
    })
    return grouped.to_dict("records")


def get_top_5_transactions(filtered_df: pd.DataFrame) -> list[dict]:
    """Топ-5 транзакций по сумме платежа"""
    top_5 = filtered_df.sort_values(by='Сумма операции с округлением', ascending=False).head(5)
    result = []
    for _, row in top_5.iterrows():
        result.append({
            "date": row['Дата операции'].strftime('%d.%m.%Y'),  # формат ДД.ММ.ГГГГ
            "amount": round(float(row['Сумма операции с округлением']), 2),
            "category": str(row['Категория']) if pd.notna(row['Категория']) else "",
            "description": str(row['Описание']) if pd.notna(row['Описание']) else ""
        })
    return result


def get_currency(end_date: str) -> dict:
    """Получение курса валют"""
    with open('../user_settings.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    currency_code = data["user_currencies"]
    symbols = ",".join(currency_code)
    url = f"https://api.apilayer.com/exchangerates_data/latest?symbols={symbols}&base=RUB"
    headers = {"apikey": API_KEY_Apilayer}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        if not data.get("success"):
            raise ValueError(f"API вернул ошибку: {data.get('error', 'unknown')}")
        rates = data["rates"]
        currency_rates = []
        for currency, rate in rates.items():
            rub_per_unit = round(1 / rate, 2)
            currency_rates.append({
                "currency": currency,
                "rate": rub_per_unit
            })

        return currency_rates

    except requests.exceptions.RequestException as e:
        print(f"Ошибка запроса к API: {e}")
        return {"currency_rates": []}

    except (KeyError, ValueError, ZeroDivisionError) as e:
        print(f"Ошибка обработки данных: {e}")
        return {"currency_rates": []}


def get_value_stocks():
    """Получение стоимости акций из S&P500"""
    with open('../user_settings.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    stocks: list = data["user_stocks"]
    symbols = ",".join(stocks)
    api_key = API_KEY_twelvedata
    url = f'https://api.twelvedata.com/price?symbol={symbols}&interval=1day&apikey={api_key}'
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        # if not data.get("success"):
        #     raise ValueError(f"API вернул ошибку: {data.get('error', 'unknown')}")
        # prices = data["symbol"]
        # stock_prices = []
        # for symbol, price in prices.items():
        #     stock_prices.append({
        #         "stock": symbol,
        #         "price": price
        #     })
        return data

    except requests.exceptions.RequestException as e:
        print(f"Ошибка запроса к API: {e}")
        return {"stock_prices": []}

    except (KeyError, ValueError, ZeroDivisionError) as e:
        print(f"Ошибка обработки данных: {e}")
        return {"stock_prices": []}


if __name__ == '__main__':
    # print("Введите дату в формате YYYY-MM-DD HH:MM:SS: ")
    # end_date = input()
    #
    # greeting = get_greeting_by_time(end_date)
    #
    # xls = read_xlsx(PATH_TO_FILE)
    #
    # start_date, end_date = parse_datetime(end_date)
    #
    # filtered_df = filtered_df_to_period(xls, start_date, end_date)
    #
    # last_digits = get_total_spent(filtered_df)
    #
    # top_5 = get_top_5_transactions(filtered_df)
    #
    # currency_rates = get_currency(end_date)

    stock_prices = get_value_stocks()

    # data = {"greeting": greeting,
    #         "cards": last_digits,
    #         "top_transactions": top_5,
    #         "currency_rates": currency_rates,
    #         "stock_prices": stock_prices
    #         }
    data = {
            "stock_prices": stock_prices
            }

    create_json(data, path_file="../data/data.json")
    print("JSON успешно сохранён в ../data/data.json")
