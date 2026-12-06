import json
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Инструмент 1: Поиск определения термина в словаре
def lookup_glossary(term: str) -> str:
    if not term or not isinstance(term, str):
        return "Термин не найден в глоссарии."
    
    term_clean = term.strip().lower()
    
    try:
        with open('data/glossary.json', 'r', encoding='utf-8') as f:
            glossary = json.load(f)
        
        if term_clean in glossary:
            return glossary[term_clean]
        else:
            return f"Термин {term} не найден в глоссарии."
            
    except FileNotFoundError:
        return "Ошибка: файл glossary.json не найден в папке data."
    except json.JSONDecodeError:
        return "Ошибка: файл glossary.json содержит некорректный JSON."

# Инструмент 2: Чтение заметок по теме
def read_notes(topic: str) -> str:
    if not topic or not isinstance(topic, str):
        return "Заметок по теме не найдено."
    
    file_path = f"data/notes/{topic.strip().lower()}.txt"
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"Заметок по теме {topic} не найдено."

# Инструмент 3: RAG-поиск по тексту книги
def search_source(query: str) -> str:
    """Ищет отрывки текста в source_text.txt, похожие на запрос."""
    if not query or not isinstance(query, str):
        return "Пустой запрос."
        
    try:
        with open('data/source_text.txt', 'r', encoding='utf-8') as f:
            full_text = f.read()
    except FileNotFoundError:
        return "Ошибка: файл source_text.txt не найден."

    chunks = [full_text[i:i+500] for i in range(0, len(full_text), 500)]
    
    vectorizer = TfidfVectorizer().fit(chunks + [query])
    vectors = vectorizer.transform(chunks + [query])
    
    similarity = cosine_similarity(vectors[-1], vectors[:-1])[0]
    
    top_indices = similarity.argsort()[-2:][::-1]
    
    result = "Найденные отрывки из книги:\n"
    for idx in top_indices:
        if similarity[idx] > 0.1:
            result += f"...{chunks[idx].strip()}...\n\n"
            
    return result if len(result) > 30 else "В книге не найдено подходящих отрывков."

# Список инструментов для модели
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_glossary",
            "description": "Ищет определение психологического термина в глоссарии.",
            "parameters": {
                "type": "object",
                "required": ["term"],
                "properties": {
                    "term": {"type": "string", "description": "Термин, например, катастрофизация"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_notes",
            "description": "Читает тематическую заметку по психологии. Доступные темы: definition, examples, research, criticism.",
            "parameters": {
                "type": "object",
                "required": ["topic"],
                "properties": {
                    "topic": {"type": "string", "description": "Тема заметки (definition, examples, research, criticism)"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_source",
            "description": "Ищет информацию по теме в тексте книги (RAG). Используй, если нужно найти подробности, которых нет в глоссарии.",
            "parameters": {
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": {"type": "string", "description": "Поисковый запрос, например, 'примеры когнитивных искажений'"}
                }
            }
        }
    }
]