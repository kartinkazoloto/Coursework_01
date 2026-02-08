import json
import requests
import logging
import pytest
from unittest.mock import patch, mock_open
import pandas as pd
from src.views import (get_greeting_by_time, get_total_spent,
                       get_top_5_transactions, get_currency, get_value_stocks)

logging.basicConfig(level=logging.INFO)

@pytest.mark.parametrize("input_time, greeting", [("2023-10-05 12:00:00", "Добрый день"),
                                                  ("2023-10-05 17:00:00", "Добрый вечер"),
                                                  ("2023-10-05 23:00:00", "Доброй ночи"),
                                                  ("2023-10-05 05:00:00", "Доброе утро")])
def test_get_greeting_by_time(input_time, greeting):
    assert get_greeting_by_time(input_time) == greeting


def test_get_greeting_by_time_error():
    with pytest.raises(ValueError):
        get_greeting_by_time("05.01.2023 10:00:00")


def test_get_total_spent():
    test_df = pd.DataFrame({
        "Статус": [
            "ок",
            "failed",
            "ок"
        ],
        "Номер карты": [
            "*7552",
            "*1234",
            "*1234"
        ],
        "Сумма операции с округлением": [
            "122.34",
            "7589.31",
            "100.00"
        ],
        "Кэшбэк": [
            "0.00",
            "0.00",
            "0.00"
        ]
    })
    result = get_total_spent(test_df)
    assert len(result) == 2
    assert result[0]["total_spent"] == 100.0
    assert result[0]["cashback"] == 0.00


def test_get_top_5_transactions(test_df):
    df = test_df.copy()
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True)

    result = get_top_5_transactions(df)
    assert len(result) == 5
    assert result[0]["amount"] == 7589.31
    assert result[0]["date"] == "15.01.2023"
    assert result[-1]["amount"] == 100.00


def test_get_currency():
    with patch('builtins.open', mock_open(read_data='{"user_currencies": ["USD", "EUR"]}')) as mocked_open:
        with patch('requests.get') as mocked_get:
            mocked_get.return_value = requests.Response()
            mocked_get.return_value.status_code = 200
            mocked_get.return_value.json = lambda: {
                "success": True,
                "rates": {
                    "USD": 0.013,  # 1 / 0.013 ≈ 76.92
                    "EUR": 0.011  # 1 / 0.011 ≈ 90.91
                }
            }
            result = get_currency()
            assert mocked_open.called, "open не был вызван"
            assert mocked_open.call_args[0][0] == '../user_settings.json', "Неверный путь к файлу"

            expected_url = "https://api.apilayer.com/exchangerates_data/latest?symbols=USD,EUR&base=RUB"
            assert mocked_get.called, "requests.get не был вызван"
            assert mocked_get.call_args[0][0] == expected_url, "Неверный URL запроса"

            assert len(result) == 2, "Неверное количество элементов в результате"
            assert result[0]["currency"] == "USD"
            assert abs(result[0]["rate"] - 76.92) < 0.01, "Неверная ставка для USD"
            assert result[1]["currency"] == "EUR"
            assert abs(result[1]["rate"] - 90.91) < 0.01, "Неверная ставка для EUR"


def test_get_value_stocks():
    with patch('builtins.open', mock_open(read_data='{"user_stocks": ["AAPL", "MSFT"]}')) as m_open:
        with patch('requests.get') as m_get:
            m_get.return_value.status_code = 200
            m_get.return_value.json = lambda: {
                "AAPL": {
                    "values": [{"open": "175.43"}]
                },
                "MSFT": {
                    "values": [{"open": "380.12"}]
                }
            }
            # result = get_value_stocks()
            # assert isinstance(result, list), "Ожидался список, но вернулся словарь/другое"
            # assert len(result) == 2
            # assert result[0]["stock"] == "AAPL"
            # assert result[0]["price"] == 175.43
            # assert result[1]["stock"] == "MSFT"
            # assert result[1]["price"] == 380.12
    with patch('builtins.open', mock_open(read_data='{"user_stocks": ["AAPL"]}')):
        with patch('requests.get') as m_get:
            m_get.return_value.status_code = 200
            m_get.return_value.json = lambda: {
                "success": False,
                "error": "Invalid symbol"
            }
            result = get_value_stocks()
            assert result == []