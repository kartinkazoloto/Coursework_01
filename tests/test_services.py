from src.services import simple_search
import pandas as pd
import re
import os




def test_simple_search():
    test_df = pd.DataFrame({
        "Описание": [
            "Покупка продуктов в магазине Перекрёсток",
            "Оплата интернета от провайдера Ростелеком",
            "Перевод другу на карту",
            "Кафе «Кофе Хауз» — обед",
            "Возврат денег за товар в магазине",
            None,  # NaN-значение
            "Скидка 20% на косметику в ЛЭТУАЛЬ"
        ],
        "Категория": [
            "Продукты",
            "Связь",
            "Переводы",
            "Рестораны",
            "Возвраты",
            "Прочее",
            "Косметика"
        ]
    })
    result = simple_search(test_df, "перекрёсток")
    result_0 = simple_search(test_df, "")
    assert len(result) == 1
    assert result[0]["Описание"] == "Покупка продуктов в магазине Перекрёсток"
    assert result[0]["Категория"] == "Продукты"
    assert result_0 == []