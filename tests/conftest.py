import pytest
import pandas as pd

@pytest.fixture
def test_df():
    return pd.DataFrame({
        "Дата операции": [
            "05.01.2023 10:00:00",
            "15.01.2023 12:00:00",
            "25.01.2023 14:00:00",
            "01.02.2023 09:00:00"
        ],
        "Сумма": [100, 200, 300, 400],
        "Категория": ["A", "B", "C", "D"]
    })
