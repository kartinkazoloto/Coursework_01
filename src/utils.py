import json
#API
from datetime import datetime
from time import strptime
from typing import Tuple

import numpy as np
# import logging
import pandas as pd


def parse_datetime(input_str: str| datetime) -> tuple[str, str]:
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
    data_dict = df.to_dict(orient='list') # словарь списков (по столбцам)
    return df, data_dict # возвращает датафрейм и словарь


def filtered_df_to_period(df, start_date, end_date):
    """Фильтр датафрейма по диапазону дат"""
    start_date = pd.to_datetime(start_date, dayfirst=True)
    end_date = pd.to_datetime(end_date, dayfirst=True)
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True, errors='coerce')

    filtered_df= df.loc[(df['Дата операции'] >= start_date) & (df['Дата операции'] <= end_date)]
    return filtered_df


def get_last_digits(df):
    """Получение списка уникальных номеров карт с удалением *"""
    cards = list(set(df.loc[:, "Номер карты"]))
    # for c in cards:
    #     c = c.replace("*", "")
    #     filtered_cards = c.append()
    return cards
    # cleaned_cards = df['Номер карты'].str.replace('*', '', regex=False).unique()
    # cleaned_cards.tolist()
    # # cleaned_cards.remove("пусто")
    # return cleaned_cards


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



