import json
import os
from datetime import datetime
import logging
import requests
import pandas as pd
from pathlib import Path
from src.utils import (read_xlsx, parse_datetime, filtered_df_to_period, create_json)
from dotenv import load_dotenv

PATH_TO_FILE = os.path.join("..", "data", "operations.xlsx")
load_dotenv("../.env")
API_KEY_Apilayer = os.getenv("API_KEY")
API_KEY_twelvedata = os.getenv("API_KEY_stocks")

log_path = Path(__file__).parent / "../logs/log_utils.log"
log_path.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(str(log_path), mode="w")
file_formatter = logging.Formatter("%(asctime)s - %(filename)s - %(levelname)s - %(message)s")
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)
logger.setLevel(logging.DEBUG)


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
        logger.info("Неверный формат даты и времени")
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
    """Топ‑5 транзакций по сумме платежа."""
    if filtered_df['Дата операции'].dtype == 'object':  # если это строки
        filtered_df['Дата операции'] = pd.to_datetime(filtered_df['Дата операции'])


    top_5 = filtered_df.sort_values(by='Сумма операции с округлением', ascending=False).head(5)
    result = []
    for _, row in top_5.iterrows():
        result.append({
            "date": row['Дата операции'].strftime('%d.%m.%Y'),
            "amount": round(float(row['Сумма операции с округлением']), 2),
            "category": str(row['Категория']) if pd.notna(row['Категория']) else "",
            "description": str(row['Описание']) if pd.notna(row['Описание']) else ""
        })
    return result


def get_currency() -> dict:
    """Получение курса валют"""
    with open('../user_settings.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    currency_code = data["user_currencies"]
    symbols = ",".join(currency_code)
    url = f"https://api.apilayer.com/exchangerates_data/latest?symbols={symbols}&base=RUB"
    headers = {"apikey": API_KEY_Apilayer}
    try:
        logger.info(f'Отправка GET-request для {symbols} на https://api.apilayer.com...')
        response = requests.get(url, headers=headers)
        logger.info(f'Запрос выполнен успешно. Код состояния: {response.status_code}')
        response.raise_for_status()
        if response.status_code != 200:
            logger.error(f'API вернул код состояния: {response.status_code} для валюты {symbols}')
            return None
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
        logger.error(f"Ошибка запроса к API: {e}")
        return {"currency_rates": []}

    except (KeyError, ValueError, ZeroDivisionError) as e:
        logger.error(f"Ошибка обработки данных - {e}")
        return {"currency_rates": []}


def get_value_stocks():
    """Получение стоимости акций из S&P500"""
    with open('../user_settings.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    stocks: list = data["user_stocks"]
    symbols = ",".join(stocks)
    url = f'https://api.twelvedata.com/time_series?symbol={symbols}&interval=1day&format=JSON"'
    headers = {"apikey": API_KEY_twelvedata}
    try:
        logger.info(f'Отправка GET-request для {symbols} на https://api.twelvedata.com...')
        response = requests.get(url, headers=headers, timeout=10)
        logger.info(f'Запрос выполнен успешно. Код состояния: {response.status_code}')
        response.raise_for_status()
        if response.status_code != 200:
            logger.error(f'API вернул код состояния: {response.status_code} для валюты {symbols}')
            return None
        data = response.json()
        if not data.get("success"):
            raise ValueError(f"API вернул ошибку: {data.get('error', 'unknown')}")
        result = []
        for k, v in data.items():
            result.append({"stock": k, "price": round(float(v.get("values")[0].get("open")), 2)})
        return result

    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка запроса к API: {e}")
        return []
    except (KeyError, ValueError, ZeroDivisionError) as e:
        logger.error(f"Ошибка обработки данных: {e}")
        return []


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

# {
# 	"AAPL": {
# 		"meta": {
# 			"symbol": "AAPL",
# 			"interval": "1min",
# 			"currency": "USD",
# 			"exchange_timezone": "America/New_York",
# 			"exchange": "NASDAQ",
# 			"mic_code": "XNGS",
# 			"type": "Common Stock"
# 		},
# 		"values": [
# 			{
# 				"datetime": "2026-02-06 15:59:00",
# 				"open": "278.29999",
# 				"high": "278.48001",
# 				"low": "278.040009",
# 				"close": "278.079987",
# 				"volume": "841789"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:58:00",
# 				"open": "278.51001",
# 				"high": "278.57999",
# 				"low": "278.29999",
# 				"close": "278.29999",
# 				"volume": "266921"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:57:00",
# 				"open": "278.59799",
# 				"high": "278.675",
# 				"low": "278.42001",
# 				"close": "278.54999",
# 				"volume": "127215"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:56:00",
# 				"open": "278.73999",
# 				"high": "278.76",
# 				"low": "278.58499",
# 				"close": "278.59000",
# 				"volume": "111762"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:55:00",
# 				"open": "278.79999",
# 				"high": "279.010010",
# 				"low": "278.51001",
# 				"close": "278.76001",
# 				"volume": "140181"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:54:00",
# 				"open": "278.87000",
# 				"high": "278.87000",
# 				"low": "278.57001",
# 				"close": "278.79001",
# 				"volume": "120855"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:53:00",
# 				"open": "278.63000",
# 				"high": "278.92999",
# 				"low": "278.53500",
# 				"close": "278.86990",
# 				"volume": "121460"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:52:00",
# 				"open": "278.63501",
# 				"high": "278.82999",
# 				"low": "278.57999",
# 				"close": "278.61499",
# 				"volume": "105363"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:51:00",
# 				"open": "278.44000",
# 				"high": "278.66000",
# 				"low": "278.36499",
# 				"close": "278.63000",
# 				"volume": "110258"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:50:00",
# 				"open": "278.16000",
# 				"high": "278.5",
# 				"low": "278.070007",
# 				"close": "278.42999",
# 				"volume": "83448"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:49:00",
# 				"open": "278.31000",
# 				"high": "278.31000",
# 				"low": "278.070007",
# 				"close": "278.15500",
# 				"volume": "51817"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:48:00",
# 				"open": "278.54999",
# 				"high": "278.58",
# 				"low": "278.29999",
# 				"close": "278.32001",
# 				"volume": "58107"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:47:00",
# 				"open": "278.38000",
# 				"high": "278.57501",
# 				"low": "278.26",
# 				"close": "278.54999",
# 				"volume": "61090"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:46:00",
# 				"open": "278.22000",
# 				"high": "278.45001",
# 				"low": "278.20999",
# 				"close": "278.39001",
# 				"volume": "56467"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:45:00",
# 				"open": "278.10001",
# 				"high": "278.23001",
# 				"low": "278.079987",
# 				"close": "278.22000",
# 				"volume": "41965"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:44:00",
# 				"open": "277.94501",
# 				"high": "278.12000",
# 				"low": "277.94000",
# 				"close": "278.10001",
# 				"volume": "44360"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:43:00",
# 				"open": "278.088989",
# 				"high": "278.14999",
# 				"low": "277.94501",
# 				"close": "277.94501",
# 				"volume": "58295"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:42:00",
# 				"open": "277.95001",
# 				"high": "278.31500",
# 				"low": "277.95001",
# 				"close": "278.10001",
# 				"volume": "68852"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:41:00",
# 				"open": "277.81000",
# 				"high": "277.95001",
# 				"low": "277.80011",
# 				"close": "277.95001",
# 				"volume": "50970"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:40:00",
# 				"open": "277.85001",
# 				"high": "277.94101",
# 				"low": "277.79001",
# 				"close": "277.81500",
# 				"volume": "41532"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:39:00",
# 				"open": "277.79999",
# 				"high": "277.85001",
# 				"low": "277.73",
# 				"close": "277.85001",
# 				"volume": "39814"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:38:00",
# 				"open": "277.76001",
# 				"high": "277.82999",
# 				"low": "277.74069",
# 				"close": "277.81000",
# 				"volume": "37962"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:37:00",
# 				"open": "277.66501",
# 				"high": "277.76501",
# 				"low": "277.66422",
# 				"close": "277.76501",
# 				"volume": "35988"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:36:00",
# 				"open": "277.86011",
# 				"high": "277.86011",
# 				"low": "277.64999",
# 				"close": "277.66000",
# 				"volume": "40149"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:35:00",
# 				"open": "277.89001",
# 				"high": "277.98001",
# 				"low": "277.84500",
# 				"close": "277.87000",
# 				"volume": "43240"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:34:00",
# 				"open": "278.0050049",
# 				"high": "278.039886",
# 				"low": "277.89999",
# 				"close": "277.89999",
# 				"volume": "58520"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:33:00",
# 				"open": "278.040009",
# 				"high": "278.06",
# 				"low": "277.97",
# 				"close": "278.010010",
# 				"volume": "44946"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:32:00",
# 				"open": "278.089996",
# 				"high": "278.09",
# 				"low": "277.95001",
# 				"close": "278.040009",
# 				"volume": "43138"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:31:00",
# 				"open": "277.89999",
# 				"high": "278.16989",
# 				"low": "277.82999",
# 				"close": "278.082489",
# 				"volume": "77871"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:30:00",
# 				"open": "277.65500",
# 				"high": "277.895",
# 				"low": "277.57001",
# 				"close": "277.89499",
# 				"volume": "270988"
# 			}
# 		],
# 		"status": "ok"
# 	},
# 	"MSFT": {
# 		"meta": {
# 			"symbol": "MSFT",
# 			"interval": "1min",
# 			"currency": "USD",
# 			"exchange_timezone": "America/New_York",
# 			"exchange": "NASDAQ",
# 			"mic_code": "XNGS",
# 			"type": "Common Stock"
# 		},
# 		"values": [
# 			{
# 				"datetime": "2026-02-06 15:59:00",
# 				"open": "401.54001",
# 				"high": "401.76999",
# 				"low": "400.78000",
# 				"close": "400.85001",
# 				"volume": "595443"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:58:00",
# 				"open": "401.73001",
# 				"high": "401.76999",
# 				"low": "401.53000",
# 				"close": "401.53000",
# 				"volume": "216952"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:57:00",
# 				"open": "401.14001",
# 				"high": "401.76501",
# 				"low": "400.98",
# 				"close": "401.73001",
# 				"volume": "241811"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:56:00",
# 				"open": "401.47000",
# 				"high": "401.5",
# 				"low": "401.10999",
# 				"close": "401.17001",
# 				"volume": "198162"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:55:00",
# 				"open": "401.76001",
# 				"high": "401.79001",
# 				"low": "401.22501",
# 				"close": "401.45001",
# 				"volume": "181134"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:54:00",
# 				"open": "401.54501",
# 				"high": "401.76001",
# 				"low": "401.39999",
# 				"close": "401.73999",
# 				"volume": "142084"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:53:00",
# 				"open": "401.17001",
# 				"high": "401.70999",
# 				"low": "401.10010",
# 				"close": "401.54999",
# 				"volume": "131699"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:52:00",
# 				"open": "401.35001",
# 				"high": "401.48999",
# 				"low": "401.079987",
# 				"close": "401.15009",
# 				"volume": "97816"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:51:00",
# 				"open": "401.029999",
# 				"high": "401.39001",
# 				"low": "400.94501",
# 				"close": "401.39001",
# 				"volume": "88960"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:50:00",
# 				"open": "400.85999",
# 				"high": "401.23001",
# 				"low": "400.51999",
# 				"close": "401.015015",
# 				"volume": "123329"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:49:00",
# 				"open": "400.82501",
# 				"high": "400.89001",
# 				"low": "400.64001",
# 				"close": "400.89001",
# 				"volume": "70182"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:48:00",
# 				"open": "400.85010",
# 				"high": "400.95001",
# 				"low": "400.75",
# 				"close": "400.82999",
# 				"volume": "62029"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:47:00",
# 				"open": "400.70999",
# 				"high": "400.86499",
# 				"low": "400.66000",
# 				"close": "400.86499",
# 				"volume": "53723"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:46:00",
# 				"open": "400.53000",
# 				"high": "400.78000",
# 				"low": "400.39499",
# 				"close": "400.73999",
# 				"volume": "48273"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:45:00",
# 				"open": "400.33499",
# 				"high": "400.66000",
# 				"low": "400.32",
# 				"close": "400.59000",
# 				"volume": "69595"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:44:00",
# 				"open": "399.97000",
# 				"high": "400.48001",
# 				"low": "399.88000",
# 				"close": "400.33499",
# 				"volume": "59712"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:43:00",
# 				"open": "400.19150",
# 				"high": "400.19821",
# 				"low": "399.95001",
# 				"close": "399.98950",
# 				"volume": "55967"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:42:00",
# 				"open": "400.29999",
# 				"high": "400.63000",
# 				"low": "400.2",
# 				"close": "400.20499",
# 				"volume": "72109"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:41:00",
# 				"open": "399.95499",
# 				"high": "400.32999",
# 				"low": "399.85999",
# 				"close": "400.28650",
# 				"volume": "63369"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:40:00",
# 				"open": "399.92001",
# 				"high": "400",
# 				"low": "399.88",
# 				"close": "399.95999",
# 				"volume": "48924"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:39:00",
# 				"open": "399.78979",
# 				"high": "400.019989",
# 				"low": "399.75",
# 				"close": "399.94000",
# 				"volume": "51493"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:38:00",
# 				"open": "399.57101",
# 				"high": "399.85001",
# 				"low": "399.57",
# 				"close": "399.78000",
# 				"volume": "50893"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:37:00",
# 				"open": "399.43011",
# 				"high": "399.59000",
# 				"low": "399.43011",
# 				"close": "399.57001",
# 				"volume": "36718"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:36:00",
# 				"open": "399.53000",
# 				"high": "399.54001",
# 				"low": "399.35999",
# 				"close": "399.44000",
# 				"volume": "31098"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:35:00",
# 				"open": "399.32001",
# 				"high": "399.60999",
# 				"low": "399.28000",
# 				"close": "399.54001",
# 				"volume": "58746"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:34:00",
# 				"open": "399.54999",
# 				"high": "399.62",
# 				"low": "399.31000",
# 				"close": "399.32501",
# 				"volume": "58782"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:33:00",
# 				"open": "399.63760",
# 				"high": "399.66000",
# 				"low": "399.45001",
# 				"close": "399.56000",
# 				"volume": "53418"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:32:00",
# 				"open": "399.70999",
# 				"high": "399.91000",
# 				"low": "399.48999",
# 				"close": "399.64499",
# 				"volume": "73071"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:31:00",
# 				"open": "399.60999",
# 				"high": "399.81000",
# 				"low": "399.57999",
# 				"close": "399.69000",
# 				"volume": "42271"
# 			},
# 			{
# 				"datetime": "2026-02-06 15:30:00",
# 				"open": "399.63000",
# 				"high": "399.69000",
# 				"low": "399.5",
# 				"close": "399.60001",
# 				"volume": "31284"
# 			}
# 		],
# 		"status": "ok"
# 	}
# }