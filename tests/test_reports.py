import pandas as pd

from src.reports import spending_by_category


def test_spending_by_category():
    df = pd.DataFrame(
        {
            "Дата операции": ["2026-01-15", "2026-02-01", "2025-10-20"],
            "Сумма операции с округлением": [100, 200, 50],
            "Категория": ["Продукты", "Продукты", "Разное"],
        }
    )

    result = spending_by_category(df, "Продукты", "2026-02-08")
    assert len(result) == 2
    assert result.iloc[0]["Сумма операции с округлением"] == 200
