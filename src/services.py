import re

import pandas as pd
import os
from src.utils import read_xlsx, create_json


PATH_TO_FILE = os.path.join("..", "data", "operations.xlsx")

def simple_search(df: pd.DataFrame, word: str) -> list[dict]:
    """Простой поиск по ключевому слову/ фразе"""
    words = word.lower().strip().split()
    if not words:
        return []

    pattern = r'\b(' + '|'.join(word for word in words) + r')\b'
    filtered_df = df[
        df['Описание'].astype(str).str.contains(pattern, flags=re.IGNORECASE, na=False) |
        df['Категория'].astype(str).str.contains(pattern, flags=re.IGNORECASE, na=False)].copy()
    return filtered_df.to_dict('records')



if __name__ == '__main__':
    print("Введите ключевое слово для поиска: ")
    word = input()
    xls = read_xlsx(PATH_TO_FILE)
    search = simple_search(xls, word)

    create_json(search, path_file="../data/search.json")
    print("JSON успешно сохранён в ../data/search.json")


