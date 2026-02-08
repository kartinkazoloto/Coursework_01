import re
import logging
import pandas as pd
import os
from pathlib import Path
from src.utils import read_xlsx, create_json

PATH_TO_FILE = os.path.join("..", "data", "operations.xlsx")
log_path = Path(__file__).parent / "../logs/log_utils.log"
log_path.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(str(log_path), mode="w")
file_formatter = logging.Formatter("%(asctime)s - %(filename)s - %(levelname)s - %(message)s")
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)
logger.setLevel(logging.DEBUG)


def simple_search(df: pd.DataFrame, word: str) -> dict:
    """Простой поиск по ключевому слову/ фразе"""
    words: list = word.lower().strip().split()
    if not words:
        logger.info("Нет слова для поиска")
        return []

    pattern = r'\b(' + '|'.join(word for word in words) + r')\b'
    filtered_df = df[
        df['Описание'].str.contains(pattern, flags=re.IGNORECASE, na=False) |
        df['Категория'].str.contains(pattern, flags=re.IGNORECASE, na=False)].copy()
    logger.info("Поиск успешно завершен")
    return filtered_df.to_dict('records')


if __name__ == '__main__':
    print("Введите ключевое слово для поиска: ")
    word = input()

    xls = read_xlsx(PATH_TO_FILE)
    search = simple_search(xls, word)

    create_json(search, path_file="../data/search.json")
    logger.info("JSON успешно сохранён в ../data/search.json")
