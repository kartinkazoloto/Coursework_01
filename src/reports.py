import json
import logging
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Callable, Optional

import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def save_report(filename: Optional[str] = None):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            result = func(*args, **kwargs)

            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_name = f"data/report_{func.__name__}_{timestamp}.json"
            else:
                file_name = filename if filename.endswith(".json") else f"{filename}.json"

            try:
                if isinstance(result, pd.DataFrame):
                    data = result.to_dict(orient="records")
                    for row in data:
                        for key, value in row.items():
                            if isinstance(value, pd.Timestamp):
                                row[key] = value.isoformat()
                    serialized_data = data
                else:
                    serialized_data = result

                with open(file_name, "w", encoding="utf-8") as f:
                    json.dump(serialized_data, f, ensure_ascii=False, indent=2)
                logger.info(f"Отчёт сохранён в файл: {file_name}")

            except Exception as e:
                logger.error(f"Ошибка при сохранении отчёта в файл {file_name}: {e}")
                raise

            return result

        return wrapper

    return decorator


@save_report()
def spending_by_category(transactions: pd.DataFrame, category: str, date: Optional[str] = None) -> pd.DataFrame:
    """
    Возвращает траты по заданной категории за последние 3 месяца от указанной даты.
    """
    required_columns = ["Дата операции", "Сумма операции с округлением", "Категория"]
    if not all(col in transactions.columns for col in required_columns):
        raise ValueError(f"Датафрейм должен содержать столбцы: {required_columns}")

    transactions["Дата операции"] = pd.to_datetime(transactions["Дата операции"], errors="coerce")

    transactions = transactions.dropna(subset=["Дата операции"])

    if date is None:
        reference_date = datetime.now()
    else:
        try:
            reference_date = pd.to_datetime(date)
        except Exception as e:
            raise ValueError(f"Некорректный формат даты: {date}. Используйте 'YYYY-MM-DD'") from e

    start_date = reference_date - timedelta(days=90)

    filtered = transactions[
        (transactions["Категория"] == category)
        & (transactions["Дата операции"] >= start_date)
        & (transactions["Дата операции"] <= reference_date)
    ]

    filtered = filtered.sort_values(by="Дата операции", ascending=False).reset_index(drop=True)

    return filtered
