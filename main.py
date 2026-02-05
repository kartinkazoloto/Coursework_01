import os
from src.views import get_greeting_by_time
from src.utils import read_xlsx, get_last_digits, filtered_df_to_period, parse_datetime, get_total_spent

# BASE_DIR = os.path.dirname(__file__)
# PATH_TO_FILE = BASE_DIR + "/data/operations.xlsx"
# , "AMZN", "GOOGL", "MSFT", "TSLA"]

if __name__ == "__main__":
    # Тестовые вызовы

# Введите текущую дату в формате YYYY-MM-DD HH:MM:SS
# диапазон для анализа - с начала месяца до текущей даты

    xls, data_dict = read_xlsx("data/operations.xlsx")
    # print(type(xls))
    # print(type(data_xls))
    # print(data_xls)
    # print(xls.head())
    start_date, end_date = parse_datetime("30.10.2021 08:30:00")
    print(f'start {start_date}, end {end_date}')
    filtered_df = filtered_df_to_period(xls, start_date, end_date)
    print(filtered_df)
    cards = get_last_digits(filtered_df)
    # print(type(cards))
    print(cards)
    total_spent = get_total_spent(filtered_df)
    print(total_spent)
    print(filtered_df["Номер карты"].dtype)  # Должен быть object (строки)
    print(filtered_df["Номер карты"].head())  # Убедитесь, что звёздочки исчезли
    print(filtered_df["Номер карты"].isna().sum())



