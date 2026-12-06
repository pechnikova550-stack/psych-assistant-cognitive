import requests
import json
from tools import TOOLS, lookup_glossary, read_notes, search_source

# Базовый URL для Ollama
URL = "http://localhost:11434/api/chat"

def _call_ollama(messages, model, use_tools=True):
    """Вспомогательная функция для отправки запроса к Ollama."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.2}
    }
    if use_tools:
        payload["tools"] = TOOLS
        
    try:
        response = requests.post(URL, json=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        raise ConnectionError("Ollama не запущена. Запустите приложение Ollama.")
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise HTTPError(f"Модель {model} не найдена. Выполните: ollama pull {model}")
        raise

def answer_agent(question: str, model: str) -> dict:
    """Ответчик: отвечает на вопрос, вызывая инструменты при необходимости."""
    messages = [
        {"role": "system", "content": "Ты — психолог-ассистент. Твоя тема — когнитивные искажения. Используй инструменты для поиска определений и заметок. Отвечай вежливо и по делу."},
        {"role": "user", "content": question}
    ]
    
    steps = []
    max_steps = 5
    
    for step_num in range(1, max_steps + 1):
        data = _call_ollama(messages, model, use_tools=True)
        message = data.get("message", {})
        content = message.get("content") or ""
        tool_calls = message.get("tool_calls", [])
        
        # Добавляем сообщение ассистента в историю (важно: один раз до цикла по вызовам)
        messages.append(message)
        
        step_info = {
            "step": step_num,
            "tool_calls": [],
            "assistant_content": content
        }
        
        if not tool_calls:
            # Если модель не вызвала инструменты, значит она дала финальный ответ
            steps.append(step_info)
            return {"answer": content, "steps": steps}
            
        # Обрабатываем вызовы инструментов
        for call in tool_calls:
            func_name = call["function"]["name"]
            args = call["function"]["arguments"]
            
            # Если args пришли строкой, превращаем в словарь
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except:
                    args = {}
                    
            # Вызываем нужную функцию
            if func_name == "lookup_glossary":
                result = lookup_glossary(args.get("term", ""))
            elif func_name == "read_notes":
                result = read_notes(args.get("topic", ""))
            elif func_name == "search_source":
                result = search_source(args.get("query", ""))
            else:
                result = f"Неизвестная функция: {func_name}"
                
            # Записываем шаг
            step_info["tool_calls"].append({
                "name": func_name,
                "args": args,
                "result": result
            })
            
            # Отправляем результат обратно в модель
            messages.append({
                "role": "tool",
                "tool_name": func_name,
                "content": result
            })
            
        steps.append(step_info)
        
    return {"answer": "Ответчик не смог дать ответ за 5 шагов.", "steps": steps}

def critic_agent(question: str, answer: str, model: str) -> str:
    """Критик: ищет ошибки, галлюцинации и сверяется с глоссарием."""
    messages = [
        {"role": "system", "content": "Ты — строгий, но справедливый Критик. Твоя задача — найти ошибки, галлюцинации, фактические неточности и слишком категоричные советы в ответе ассистента. Обязательно сверяй определения терминов с глоссарием, используя инструмент lookup_glossary. Если определение в ответе расходится с глоссарием, напиши: 'Определение термина «X» расходится с глоссарием: в ответе — «...», в глоссарии — «...»'. Не переписывай ответ, просто перечисли проблемы. Если проблем нет, напиши 'Проблем не найдено'."},
        {"role": "user", "content": f"Вопрос: {question}\n\nОтвет ассистента:\n{answer}"}
    ]
    
    max_steps = 5
    for _ in range(max_steps):
        data = _call_ollama(messages, model, use_tools=True)
        message = data.get("message", {})
        content = message.get("content") or ""
        tool_calls = message.get("tool_calls", [])
        
        messages.append(message)
        
        if not tool_calls:
            return content
            
        for call in tool_calls:
            func_name = call["function"]["name"]
            args = call["function"]["arguments"]
            if isinstance(args, str):
                try: args = json.loads(args)
                except: args = {}
                
            if func_name == "lookup_glossary":
                result = lookup_glossary(args.get("term", ""))
            elif func_name == "read_notes":
                result = read_notes(args.get("topic", ""))
            else:
                result = f"Неизвестная функция: {func_name}"
                
            messages.append({
                "role": "tool",
                "tool_name": func_name,
                "content": result
            })
            
    return "Критик не смог завершить проверку."

def corrector_agent(question: str, answer: str, critique: str, model: str) -> str:
    """Корректор: переписывает ответ с учетом замечаний Критика."""
    # Если критик не нашел проблем, возвращаем исходный ответ
    if "Проблем не найдено" in critique:
        return answer
        
    messages = [
        {"role": "system", "content": "Ты — Корректор. Твоя задача — переписать ответ ассистента, исправив ошибки, указанные Критиком. Не добавляй фактов, которых не было в исходном ответе или в глоссарии. Сделай ответ точным и безопасным."},
        {"role": "user", "content": f"Вопрос: {question}\n\nИсходный ответ:\n{answer}\n\nЗамечания Критика:\n{critique}\n\nНапиши исправленный ответ:"}
    ]
    
    data = _call_ollama(messages, model, use_tools=False)
    message = data.get("message", {})
    content = message.get("content") or ""
    return content

def judge_agent(question: str, answer: str, final_answer: str, model: str) -> dict:
    """Судья: оценивает, насколько итоговый ответ лучше исходного."""
    messages = [
        {"role": "system", "content": "Ты — Судья. Оцени, насколько итоговый ответ лучше исходного. Верни ТОЛЬКО JSON в формате: {\"score\": число от 1 до 10, \"reason\": \"обоснование одним предложением\"}. Если итоговый ответ не лучше исходного, ставь оценку от 1 до 5. Если лучше — от 6 до 10."},
        {"role": "user", "content": f"Вопрос: {question}\n\nИсходный ответ:\n{answer}\n\nИтоговый ответ:\n{final_answer}"}
    ]
    
    try:
        data = _call_ollama(messages, model, use_tools=False)
        content = data.get("message", {}).get("content") or ""
        
        # Пытаемся вытащить JSON из ответа
        start = content.find('{')
        end = content.rfind('}') + 1
        if start != -1 and end != 0:
            json_str = content[start:end]
            result = json.loads(json_str)
            return {
                "score": int(result.get("score", 0)),
                "reason": str(result.get("reason", ""))
            }
        else:
            return {"score": 0, "reason": content}
            
    except Exception as e:
        return {"score": 0, "reason": f"Ошибка парсинга JSON: {str(e)}"}