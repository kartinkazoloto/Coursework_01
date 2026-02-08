import logging
import os
from pathlib import Path

from src.reports import spending_by_category
from src.services import simple_search
from src.utils import create_json, filtered_df_to_period, parse_datetime, read_xlsx
from src.views import get_currency, get_greeting_by_time, get_top_5_transactions, get_total_spent, get_value_stocks

log_path = Path(__file__).parent / "logs/log_main.log"
log_path.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(str(log_path), mode="w")
file_formatter = logging.Formatter("%(asctime)s - %(filename)s - %(levelname)s - %(message)s")
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)
logger.setLevel(logging.DEBUG)

PATH_TO_FILE = os.path.join("data", "operations.xlsx")


def main() -> None:
    """Страница Главная"""
    print("Введите дату в формате YYYY-MM-DD HH:MM:SS: ")
    end_date = input()

    greeting = get_greeting_by_time(end_date)

    xls = read_xlsx(PATH_TO_FILE)

    start_date, end_date = parse_datetime(end_date)

    filtered_df = filtered_df_to_period(xls, start_date, end_date)

    last_digits = get_total_spent(filtered_df)

    top_5 = get_top_5_transactions(filtered_df)

    currency_rates = get_currency()

    stock_prices = get_value_stocks()

    data = {
        "greeting": greeting,
        "cards": last_digits,
        "top_transactions": top_5,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }

    create_json(data, path_file="data/data.json")
    logger.info("JSON успешно сохранён в data/data.json")
    print("JSON успешно сохранён в data/data.json")

    """Сервис Простой поиск"""
    print("Введите ключевое слово для поиска: ")
    word = input()

    xls = read_xlsx(PATH_TO_FILE)
    search = simple_search(xls, word)

    create_json(search, path_file="data/search.json")
    logger.info("JSON успешно сохранён в data/search.json")
    print("JSON успешно сохранён в data/search.json")

    """Отчеты"""
    print("Введите название категории: ")
    category = input()
    print("Введите дату, либо оставьте пустым для выбора текущей даты. ")
    date = input()
    spending_by_category(xls, category, date)
    logger.info("DataFrame успешно сохранён")
    print("JSON успешно сохранён")


if __name__ == "__main__":
    main()
