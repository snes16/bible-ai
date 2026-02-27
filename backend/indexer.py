"""
Скрипт для разовой индексации Библии.
Запускается один раз перед запуском сервера:

    python indexer.py

После этого ./chroma_db/ будет содержать векторную БД
и сервер будет использовать её при каждом запросе.
"""

import json
import os
import sys
import urllib.request


BIBLE_URL = "https://raw.githubusercontent.com/thiagobodruk/bible/master/json/ru_synodal.json"
BIBLE_PATH = "data/bible.json"

# Перевод названий книг с английского на русский
BOOK_NAMES = {
    "Genesis": "Бытие", "Exodus": "Исход", "Leviticus": "Левит",
    "Numbers": "Числа", "Deuteronomy": "Второзаконие", "Joshua": "Иисус Навин",
    "Judges": "Судьи", "Ruth": "Руфь", "1 Samuel": "1 Царств",
    "2 Samuel": "2 Царств", "1 Kings": "3 Царств", "2 Kings": "4 Царств",
    "1 Chronicles": "1 Паралипоменон", "2 Chronicles": "2 Паралипоменон",
    "Ezra": "Ездра", "Nehemiah": "Неемия", "Esther": "Есфирь",
    "Job": "Иов", "Psalms": "Псалтирь", "Proverbs": "Притчи",
    "Ecclesiastes": "Екклесиаст", "Song of Solomon": "Песня Песней",
    "Isaiah": "Исаия", "Jeremiah": "Иеремия", "Lamentations": "Плач Иеремии",
    "Ezekiel": "Иезекииль", "Daniel": "Даниил", "Hosea": "Осия",
    "Joel": "Иоиль", "Amos": "Амос", "Obadiah": "Авдий",
    "Jonah": "Иона", "Micah": "Михей", "Nahum": "Наум",
    "Habakkuk": "Аввакум", "Zephaniah": "Софония", "Haggai": "Аггей",
    "Zechariah": "Захария", "Malachi": "Малахия", "Matthew": "Матфей",
    "Mark": "Марк", "Luke": "Лука", "John": "Иоанн", "Acts": "Деяния",
    "Romans": "Римлянам", "1 Corinthians": "1 Коринфянам",
    "2 Corinthians": "2 Коринфянам", "Galatians": "Галатам",
    "Ephesians": "Ефесянам", "Philippians": "Филиппийцам",
    "Colossians": "Колоссянам", "1 Thessalonians": "1 Фессалоникийцам",
    "2 Thessalonians": "2 Фессалоникийцам", "1 Timothy": "1 Тимофею",
    "2 Timothy": "2 Тимофею", "Titus": "Титу", "Philemon": "Филимону",
    "Hebrews": "Евреям", "James": "Иакова", "1 Peter": "1 Петра",
    "2 Peter": "2 Петра", "1 John": "1 Иоанна", "2 John": "2 Иоанна",
    "3 John": "3 Иоанна", "Jude": "Иуда", "Revelation": "Откровение",
}


def download_bible():
    if os.path.exists(BIBLE_PATH):
        print(f"Файл {BIBLE_PATH} уже существует, пропускаем загрузку.")
        return

    os.makedirs("data", exist_ok=True)
    print(f"Скачиваем Библию (Синодальный перевод)...")

    try:
        urllib.request.urlretrieve(BIBLE_URL, BIBLE_PATH)
        print(f"Сохранено в {BIBLE_PATH}")
    except Exception as e:
        print(f"Ошибка при скачивании: {e}")
        sys.exit(1)


def convert_to_internal_format(raw_path: str) -> list:
    """Файл уже в плоском формате, просто переводим названия книг на русский."""
    with open(raw_path, "r", encoding="utf-8-sig") as f:
        raw = json.load(f)

    verses = []
    for item in raw:
        book_en = item["book"]
        book_ru = BOOK_NAMES.get(book_en, book_en)
        if item["text"].strip():
            verses.append({
                "book": book_ru,
                "chapter": item["chapter"],
                "verse": item["verse"],
                "text": item["text"].strip(),
            })

    return verses


def save_converted(verses: list):
    with open(BIBLE_PATH, "w", encoding="utf-8") as f:
        json.dump(verses, f, ensure_ascii=False, indent=2)
    print(f"Конвертировано и сохранено: {len(verses)} стихов")


def main():
    print("=" * 50)
    print("  Bible AI — Индексация Библии")
    print("=" * 50)

    download_bible()

    print("\nКонвертируем формат...")
    verses = convert_to_internal_format(BIBLE_PATH)
    save_converted(verses)

    print("\nЗапускаем индексацию в Chroma...")
    from rag_pipeline import RAGPipeline

    rag = RAGPipeline()

    if rag.is_indexed():
        print(f"\nБиблия уже проиндексирована! Стихов в БД: {rag.collection.count()}")
        answer = input("Переиндексировать заново? (y/n): ").strip().lower()
        if answer != "y":
            print("Выходим.")
            return
        rag.client.delete_collection("bible_verses")
        rag.collection = rag.client.get_or_create_collection(
            name="bible_verses",
            metadata={"hnsw:space": "cosine"}
        )

    count = rag.index(BIBLE_PATH)

    print("\n" + "=" * 50)
    print(f"  Готово! Проиндексировано {count} стихов.")
    print(f"  БД сохранена в ./chroma_db/")
    print(f"  Теперь запускай сервер: python main.py")
    print("=" * 50)


if __name__ == "__main__":
    main()