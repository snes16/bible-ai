import json
import os
from typing import List, Dict
from sentence_transformers import SentenceTransformer
import chromadb

# Путь где Chroma сохраняет векторную БД на диск
CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "bible_verses"

# Модель векторизации — скачается автоматически при первом запуске (~118 MB)
EMBEDDING_MODEL = "cointegrated/rubert-tiny2"


class RAGPipeline:
    def __init__(self):
        print("Загружаем модель векторизации...")
        self.model = SentenceTransformer(EMBEDDING_MODEL)

        # Инициализируем Chroma с сохранением на диск
        self.client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            # Cosine similarity — лучше для семантического поиска
            metadata={"hnsw:space": "cosine"}
        )
        print(f"Chroma загружена. Стихов в БД: {self.collection.count()}")

    def is_indexed(self) -> bool:
        """Проверяет что Библия уже проиндексирована"""
        return self.collection.count() > 0

    def index(self, bible_path: str) -> int:
        """
        Индексация Библии из JSON файла.
        
        Ожидаемый формат bible.json:
        [
            {
                "book": "Бытие",
                "chapter": 1,
                "verse": 1,
                "text": "В начале сотворил Бог небо и землю."
            },
            ...
        ]
        
        Запускается ОДИН РАЗ. После этого данные хранятся в ./chroma_db/
        """
        if self.is_indexed():
            print("Библия уже проиндексирована, пропускаем.")
            return self.collection.count()

        print(f"Читаем Библию из {bible_path}...")
        with open(bible_path, "r", encoding="utf-8") as f:
            bible = json.load(f)

        texts = []      # тексты стихов для векторизации
        ids = []        # уникальный id каждого стиха
        metadatas = []  # метаданные: книга, глава, стих

        for verse in bible:
            source = f"{verse['book']} {verse['chapter']}:{verse['verse']}"
            texts.append(verse["text"])
            ids.append(source)
            metadatas.append({
                "book": verse["book"],
                "chapter": verse["chapter"],
                "verse": verse["verse"],
                "source": source,
            })

        # Индексируем батчами — не грузим всё в память сразу
        BATCH_SIZE = 500
        total = len(texts)
        print(f"Начинаем индексацию {total} стихов...")

        for i in range(0, total, BATCH_SIZE):
            batch_texts = texts[i:i + BATCH_SIZE]
            batch_ids = ids[i:i + BATCH_SIZE]
            batch_meta = metadatas[i:i + BATCH_SIZE]

            # Векторизуем батч
            embeddings = self.model.encode(
                batch_texts,
                show_progress_bar=False,
                convert_to_list=True,
            )

            # Сохраняем в Chroma
            self.collection.add(
                documents=batch_texts,
                embeddings=embeddings,
                ids=batch_ids,
                metadatas=batch_meta,
            )

            print(f"  Проиндексировано: {min(i + BATCH_SIZE, total)}/{total}")

        print(f"Индексация завершена! Всего стихов: {total}")
        return total

    def search(self, question: str, top_k: int = 5) -> List[Dict]:
        """
        Поиск релевантных стихов по вопросу.
        
        Возвращает список словарей:
        [
            {
                "source": "Матфей 6:14",
                "text": "Ибо если вы будете прощать людям...",
                "score": 0.87
            },
            ...
        ]
        """
        # Векторизуем вопрос
        query_embedding = self.model.encode(
            question,
            convert_to_list=True,
        )

        # Ищем в Chroma
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        # Форматируем результат
        verses = []
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for text, meta, distance in zip(documents, metadatas, distances):
            # Chroma с cosine возвращает distance (0 = идентично, 2 = противоположно)
            # Конвертируем в score от 0 до 1
            score = round(1 - distance / 2, 3)

            verses.append({
                "source": meta["source"],
                "text": text,
                "score": score,
            })

        # Сортируем по релевантности
        verses.sort(key=lambda x: x["score"], reverse=True)
        return verses