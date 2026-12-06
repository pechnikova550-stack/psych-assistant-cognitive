import json
import os

# Инструмент 1: Поиск определения термина в словаре
def lookup_glossary(term: str) -> str:
    # Защита от пустого ввода
    if not term or not isinstance(term, str):
        return "Термин не найден в глоссарии."
    
    # Очищаем термин от лишних пробелов и переводим в нижний регистр
    term_clean = term.strip().lower()
    
    try:
        # Открываем файл со словарем (glossary.json)
        with open('data/glossary.json', 'r', encoding='utf-8') as f:
            glossary = json.load(f)
        
        # Ищем термин. Если нашли — возвращаем определение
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
    # Защита от пустого ввода
    if not topic or not isinstance(topic, str):
        return "Заметок по теме не найдено."
    
    # Формируем путь к файлу (например, data/notes/definition.txt)
    file_path = f"data/notes/{topic.strip().lower()}.txt"
    
    try:
        # Пытаемся открыть и прочитать файл
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"Заметок по теме {topic} не найдено."

# Список инструментов для модели (описание для ИИ, чтобы он знал, что можно вызывать)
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
    }
]