import json
import os
# API
from datetime import datetime
from time import strptime

import numpy as np
# import logging
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv("../.env")
API_KEY = os.getenv("API_KEY")
PATH_TO_FILE = os.path.join("..", "data", "operations.xlsx")


def parse_datetime(input_str: str | datetime) -> tuple[str, str]:
    try:
        if isinstance(input_str, datetime):
            dt = input_str
        else:
            dt = datetime.strptime(input_str, "%d.%m.%Y %H:%M:%S")
        end_date = dt.strftime("%d.%m.%Y %H:%M:%S")
        start_date = f"01.{dt.month:02d}.{dt.year} 00:00:00"
        return start_date, end_date
    except ValueError as e:
        raise ValueError(f"Неверный формат даты и времени: {input_str}. Ожидается 'YYYY-MM-DD HH:MM:SS'.") from e


def read_xlsx(path_file):
    """Чтение файла excel"""
    # df = pd.read_excel(path_file, na_values=["пусто", ""])
    df = pd.read_excel(path_file)
    # df_replaced = df.replace({np.nan: 'пусто'})
    # df_replaced = df.replace({np.nan: ''})
    data_dict = df.to_dict(orient='list')  # словарь списков (по столбцам)
    return df, data_dict  # возвращает датафрейм и словарь


def filtered_df_to_period(df, start_date, end_date):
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


def get_total_spent(filtered_df):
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
        "Кэшбэк": "cashback"
    }).reset_index()
    grouped.rename(columns={"Номер карты": "last_digits"}, inplace=True)
    result = grouped.to_dict("records")
    return result


def get_top_5_transactions(filtered_df):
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


def get_currency(end_date):
    currency_code = ["USD", "EUR"]
    symbols = ",".join(currency_code)
    url = f"https://api.apilayer.com/exchangerates_data/latest?symbols={symbols}&base=RUB"
    headers = {"apikey": API_KEY}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Проверяет HTTP‑статус (4xx, 5xx)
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


if __name__ == '__main__':
    xls, data_dict = read_xlsx(PATH_TO_FILE)
    # print(type(xls))
    # print(type(data_xls))
    # print(data_xls)
    print(xls.head())
    start_date, end_date = parse_datetime("30.10.2021 08:30:00")
    print(f'start {start_date}, end {end_date}')
    filtered_df = filtered_df_to_period(xls, start_date, end_date)
    print(filtered_df)
    cards = get_last_digits(filtered_df)
    # print(type(cards))
    print(cards)
    total_spent = get_total_spent(filtered_df)
    print(total_spent)
    # print(filtered_df["Номер карты"].dtype)  # Должен быть object (строки)
    # print(filtered_df["Номер карты"].head())  # Убедитесь, что звёздочки исчезли
    # print(filtered_df["Номер карты"].isna().sum())
    top_5 = get_top_5_transactions(filtered_df)
    print(top_5)
    currency_rates = get_currency(end_date)
    print(currency_rates)