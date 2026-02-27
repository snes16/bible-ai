from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn

# Используем относительные импорты, так как backend — пакет
from rag_pipeline import RAGPipeline
from llm_client import LLMClient, LLMConfig

app = FastAPI(title="Bible AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


rag = RAGPipeline()


# --- Модели запросов ---

class AskRequest(BaseModel):
    question: str
    llm_provider: str          # "claude" | "gemini" | "groq" | "ollama"
    api_key: Optional[str] = None    # None если ollama (локальная)
    model_name: Optional[str] = None  # можно передать конкретную модель


class IndexRequest(BaseModel):
    bible_path: str = "data/bible.json" 



@app.get("/")
def root():
    return {"status": "ok", "message": "Bible AI API работает"}


@app.get("/health")
def health():
    """Проверка что сервер живой — Flet пингует при запуске"""
    return {"status": "ok", "indexed": rag.is_indexed()}


@app.post("/index")
def index_bible(request: IndexRequest):
    """
    Индексация Библии — запускается ОДИН РАЗ.
    После этого векторная БД сохраняется на диск
    и при следующем запуске сервера загружается автоматически.
    """
    try:
        count = rag.index(request.bible_path)
        return {"status": "ok", "verses_indexed": count}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Файл не найден: {request.bible_path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ask")
def ask(request: AskRequest):
    """
    Основной эндпоинт — принимает вопрос, возвращает ответ с цитатами.
    
    Пример запроса:
    {
        "question": "Что Библия говорит о прощении?",
        "llm_provider": "claude",
        "api_key": "sk-ant-...",
        "model_name": null
    }
    """
    if not rag.is_indexed():
        raise HTTPException(
            status_code=503,
            detail="Библия не проиндексирована. Сначала вызови POST /index"
        )

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Вопрос не может быть пустым")


    verses = rag.search(request.question, top_k=5)

    if not verses:
        raise HTTPException(status_code=404, detail="Не удалось найти релевантные стихи")

    llm_config = LLMConfig(
        provider=request.llm_provider,
        api_key=request.api_key,
        model_name=request.model_name,
    )


    try:
        llm = LLMClient(llm_config)
        answer = llm.generate(
            question=request.question,
            verses=verses,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=502, detail=f"Ошибка LLM: {str(e)}")

    return {
        "answer": answer,
        "verses_used": verses,  
    }


@app.get("/search")
def search(q: str, top_k: int = 5):
    """
    Поиск стихов без генерации ответа — полезно для отладки.
    Например: GET /search?q=прощение&top_k=3
    """
    if not rag.is_indexed():
        raise HTTPException(status_code=503, detail="Библия не проиндексирована")

    verses = rag.search(q, top_k=top_k)
    return {"query": q, "results": verses}


if __name__ == "__main__":
    # Запускаем напрямую объект app, чтобы uvicorn не переимпортировал модуль по строке
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)