# ✝ Bible AI

ИИ-помощник который отвечает на вопросы согласно Библии, приводя цитаты из Синодального перевода. Поддерживает любой LLM провайдер — Claude, Gemini, Groq или локальную модель через Ollama, но тестил я только на Ollama xdxdxd.

---

## Структура проекта

```
bible-ai/
├── backend/
│   ├── main.py           # FastAPI сервер
│   ├── rag_pipeline.py   # Поиск по Библии (RAG)
│   ├── llm_client.py     # Подключение LLM провайдеров
│   ├── indexer.py        # Разовая индексация Библии
│   ├── requirements.txt  # Зависимости
│   └── data/
│       └── bible.json    # Библия (скачается автоматически)
└── frontend/
    └── main.py           # Flet мобильное приложение
```

---

## Требования

- Python **3.11** (3.12+ не поддерживается из-за chromadb)
- Ollama 

---

## Установка

### 1. Клонируй репозиторий

```bash
git clone https://github.com/yourusername/bible-ai.git
cd bible-ai
```

### 2. Создай виртуальное окружение

```powershell
py -3.11 -m venv venv311
venv311\Scripts\activate
```

### 3. Установи зависимости бэкенда

```powershell
cd backend
pip install -r requirements.txt
```

### 4. Установи зависимости фронтенда

```powershell
cd ..\frontend
pip install flet httpx
```

---

## Запуск

### Шаг 1 — Индексация Библии (один раз)

```powershell
cd backend
venv311\Scripts\activate
python indexer.py
```

Скрипт автоматически скачает Синодальный перевод Библии (~30 000 стихов) и проиндексирует его в векторную БД. Занимает 5-10 минут. Повторно запускать не нужно.

### Шаг 2 — Запуск сервера

```powershell
cd backend
venv311\Scripts\activate
python main.py
```

Сервер запустится на `http://localhost:8000`. Проверить что работает:
```
http://localhost:8000/health
```
Должно вернуть `{"status":"ok","indexed":true}`.

### Шаг 3 — Запуск приложения

В отдельном окне PowerShell:

```powershell
cd frontend
venv311\Scripts\activate
python main.py
```

---

## Настройка LLM

При первом запуске нажми ⚙️ в шапке приложения и выбери провайдера:

| Провайдер | API ключ | Где получить |
|-----------|----------|--------------|
| Claude | Да | console.anthropic.com |
| Gemini | Да | aistudio.google.com (есть бесплатный tier) |
| Groq | Да | console.groq.com (есть бесплатный tier) |
| Ollama | Не нужен | Локальная модель |

### Настройка Ollama (локально, бесплатно)

1. Скачай Ollama: https://ollama.com
2. Установи модель:
```powershell
ollama pull mistral
```
3. В настройках приложения выбери провайдер `ollama`, поле модели — `mistral`, API ключ оставь пустым.

---

## Как это работает

```
Вопрос пользователя
       ↓
Векторизация вопроса (rubert-tiny2)
       ↓
Поиск топ-5 похожих стихов в Chroma DB
       ↓
Стихи + вопрос → LLM
       ↓
Ответ с цитатами из Библии
```

- **Embedding модель:** `cointegrated/rubert-tiny2` — лёгкая русскоязычная модель (~118 MB), работает локально
- **Векторная БД:** ChromaDB — хранится в `backend/chroma_db/`, не требует отдельного сервера
- **Сервер:** FastAPI + Uvicorn
- **Приложение:** Flet (работает на Windows, macOS, Linux, Android, iOS)

---

## API эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/health` | Статус сервера и индексации |
| POST | `/ask` | Задать вопрос |
| POST | `/index` | Переиндексировать Библию |
| GET | `/search?q=...` | Поиск стихов без LLM |

Пример запроса к `/ask`:
```json
{
    "question": "Что Библия говорит о прощении?",
    "llm_provider": "ollama",
    "model_name": "mistral",
    "api_key": null
}
```

---

## Возможные проблемы

**`chromadb` не устанавливается**
Нужны Microsoft C++ Build Tools: https://visualstudio.microsoft.com/visual-cpp-build-tools/

**Сервер показывает `indexed: false`**
Запусти `python indexer.py` из папки `backend`, затем перезапусти сервер.