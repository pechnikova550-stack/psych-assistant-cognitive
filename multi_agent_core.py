from agents import answer_agent, critic_agent, corrector_agent, judge_agent

def run_pipeline(question: str, model: str) -> dict:
    """
    Пропускает вопрос через цепочку: Ответчик -> Критик -> Корректор -> Судья.
    Возвращает словарь с результатами всех этапов.
    """
    
    # 1. Ответчик
    answer_result = answer_agent(question, model)
    answer = answer_result["answer"]
    answer_steps = answer_result["steps"]
    
    # Если Ответчик не справился, остальных не вызываем
    if answer.startswith("Ответчик не смог"):
        return {
            "question": question,
            "answer": answer,
            "answer_steps": answer_steps,
            "critique": "Агенты не вызывались из-за ошибки Ответчика.",
            "final": answer,
            "judge": {"score": 0, "reason": "Ошибка Ответчика"},
            "changed": False
        }
        
    # 2. Критик
    critique = critic_agent(question, answer, model)
    
    # 3. Корректор
    final_answer = corrector_agent(question, answer, critique, model)
    
    # 4. Судья
    judge_result = judge_agent(question, answer, final_answer, model)
    
    # Проверяем, изменился ли ответ
    changed = (final_answer.strip() != answer.strip())
    
    return {
        "question": question,
        "answer": answer,
        "answer_steps": answer_steps,
        "critique": critique,
        "final": final_answer,
        "judge": judge_result,
        "changed": changed
    }