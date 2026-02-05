import json
import os
from asyncio import timeout
from datetime import datetime
from time import strptime

import numpy as np
# import logging
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv("../.env")
API_KEY = os.getenv("API_KEY")
API_KEY_stocks = os.getenv("API_KEY_stocks")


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
        raise ValueError(f"Неверный формат даты и времени: {input_str}. Ожидается 'YYYY-MM-DD HH:MM:SS'.") from e


def read_xlsx(path_file: str) -> pd.DataFrame:
    """Чтение файла excel"""
    df = pd.read_excel(path_file)
    return df


def filtered_df_to_period(df: pd.DataFrame, start_date: str, end_date: str) -> pd.DataFrame:
    """Фильтр датафрейма по диапазону дат"""
    start_date = pd.to_datetime(start_date, dayfirst=True)
    end_date = pd.to_datetime(end_date, dayfirst=True)
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True, errors='coerce')

    filtered_df = df.loc[(df['Дата операции'] >= start_date) & (df['Дата операции'] <= end_date)]
    return filtered_df


def get_last_digits(df):
    """Получение списка уникальных номеров карт"""
    cards = list(set(df.loc[:, "Номер карты"]))
    return cards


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
    # отфильтрованный по дате, сортировка по убыванию суммы, вывод списка словарей с данными по транзакциям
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


def get_currency(end_date:str) -> dict:
    """Получение курса валют"""
    with open('../user_settings.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    currency_code = data["user_currencies"]
    symbols = ",".join(currency_code)
    url = f"https://api.apilayer.com/exchangerates_data/latest?symbols={symbols}&base=RUB"
    headers = {"apikey": API_KEY}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        if not data.get("success"):
            raise ValueError(f"API вернул ошибку: {data.get('error', 'unknown')}")
        rates = data["rates"]  # Например: {"USD": 0.013115, "EUR": 0.011107}
        currency_rates = []
        for currency, rate in rates.items():
            # Обратный курс: 1 единица валюты = X RUB
            # Например, если 1 RUB = 0.013115 USD → 1 USD = 1 / 0.013115 ≈ 76.25 RUB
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


def get_value_stocks(end_date):
    """Получение стоимости акций из S&P500"""
    with open('../user_settings.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    stocks: list = data["user_stocks"]
    symbols = ",".join(stocks)
    api_key = API_KEY_stocks
    url = f'https://api.twelvedata.com/price?symbol={symbols}&interval=1day&apikey={api_key}'
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if not data.get("success"):
            raise ValueError(f"API вернул ошибку: {data.get('error', 'unknown')}")
        prices = data["price"]
        stock_prices = []
        for stock, price in prices.items():
            stock_prices.append({
                "stock": stock,
                "price": price
            })
        return stock_prices

    except requests.exceptions.RequestException as e:
        print(f"Ошибка запроса к API: {e}")
        return {"stock_prices": []}

    except (KeyError, ValueError, ZeroDivisionError) as e:
        print(f"Ошибка обработки данных: {e}")
        return {"stock_prices": []}

# if __name__ == '__main__':
#     stocks = get_value_stoks('2021-10-11 11:11:11')
#     print(stocks)
#

def create_json(data:dict):
    """Создание JSON-ответа"""

    with open('../data/data.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


