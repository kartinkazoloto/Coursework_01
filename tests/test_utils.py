import pandas as pd
import json
import os
from datetime import datetime
import unittest.mock as mock
import pytest


from src.utils import parse_datetime, read_xlsx, filtered_df_to_period, create_json



def test_parse_datetime():
    """Тесты для функции parse_datetime."""
    print("Тестируем parse_datetime...")
    start, end = parse_datetime("2023-12-25 10:30:45")
    assert start == "01.12.2023 00:00:00"
    assert end == "25.12.2023 10:30:45"
    try:
        parse_datetime("25.12.2023 10:30:45")  # не соответствует %Y-%m-%d
        assert False, "Не выброшено исключение на неверный формат"
    except ValueError as e:
        assert "Неверный формат даты и времени" in str(e)


def test_read_xlsx(test_df):
    """Тесты для функции read_xlsx."""
    test_file = "test_data.xlsx"
    test_df.to_excel(test_file, index=False)

    df = read_xlsx(test_file)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 4
    assert list(df.columns) == ["Дата операции", "Сумма", "Категория"]

    try:
        read_xlsx("non_existent.xlsx")
        assert False, "Не выброшено исключение при отсутствии файла"
    except FileNotFoundError:
        pass
    os.remove(test_file)


def test_filtered_df_to_period(test_df):
    """Тесты для функции filtered_df_to_period."""

    result = filtered_df_to_period(test_df, "01.01.2023 00:00:00", "31.01.2023 23:59:59")
    assert len(result) == 3
    assert all(result["Дата операции"].dt.month == 1)

    result = filtered_df_to_period(test_df, "01.03.2023", "31.03.2023")
    assert len(result) == 0

    result = filtered_df_to_period(test_df, "15.01.2023 12:00:00", "15.01.2023 12:00:00")
    assert len(result) == 1
    assert result.iloc[0]["Сумма"] == 200

    try:
        filtered_df_to_period(test_df, "invalid_date", "31.01.2023")
        assert False, "Не выброшено исключение на неверную дату"
    except Exception as e:
        assert isinstance(e, (ValueError, pd.errors.ParserError))


def test_create_json():
    """Тесты для функции create_json."""
    test_data = {"key": "value", "numbers": [1, 2, 3]}
    test_file = "test_output.json"

    create_json(test_data, test_file)
    assert os.path.exists(test_file)

    with open(test_file, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    assert loaded == test_data

    new_data = {"updated": True}
    create_json(new_data, test_file)
    with open(test_file, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    assert loaded == new_data

    try:
        create_json(test_data, "nonexistent_dir/test.json")
        assert False, "Не выброшено исключение при неверном пути"
    except (FileNotFoundError, OSError):
        pass
    if os.path.exists(test_file):
        os.remove(test_file)