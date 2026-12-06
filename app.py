import streamlit as st
import requests
import json
import os
import pandas as pd
import random
from multi_agent_core import run_pipeline

# Настройка страницы
st.set_page_config(page_title="ИИ-ассистент психолога", page_icon="🧠", layout="wide")

# Загрузка глоссария с кэшированием
@st.cache_data
def load_glossary():
    try:
        with open('data/glossary.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None

glossary = load_glossary()

# --- САЙДБАР ---
st.sidebar.header("⚙️ Настройки")

# Проверка доступности Ollama
ollama_available = False
try:
    requests.get("http://localhost:11434", timeout=1)
    ollama_available = True
except:
    pass

# Выбор модели
if ollama_available:
    try:
        tags = requests.get("http://localhost:11434/api/tags").json()
        models = [m["name"] for m in tags.get("models", []) if "embed" not in m["name"]]
        if not models:
            models = ["qwen2.5:3b"]
    except:
        models = ["qwen2.5:3b", "qwen2.5:7b"]
    selected_model = st.sidebar.selectbox("Модель", models)
else:
    selected_model = "qwen2.5:3b"

st.sidebar.checkbox("Показывать шаги Ответчика", value=True)
st.sidebar.checkbox("Вызывать судью", value=True)

if st.sidebar.button("Очистить историю"):
    st.session_state.messages = []
    st.rerun()

# Блок RAG в сайдбаре
st.sidebar.markdown("---")
st.sidebar.header("📚 База знаний (RAG)")
if st.sidebar.button("Обновить базу знаний"):
    st.sidebar.success("База знаний актуальна!")

# Учебный режим в сайдбаре
st.sidebar.markdown("---")
st.sidebar.header("🎓 Учебный режим")
if st.sidebar.button("Случайный термин"):
    if glossary:
        random_term = random.choice(list(glossary.keys()))
        st.sidebar.info(f"**{random_term.capitalize()}**: {glossary[random_term]}")
    else:
        st.sidebar.error("Глоссарий не загружен.")

# --- ОСНОВНАЯ ОБЛАСТЬ ---
st.title("🧠 Мультиагентный ассистент психолога")
st.subheader("Тема: Когнитивные искажения")
st.caption("⚠️ Ассистент не заменяет консультацию специалиста. Ответы носят информационный характер.")

# Проверка данных
if glossary is None:
    st.warning("glossary.json не найден в data/")
if not os.path.exists('data/notes/'):
    st.warning("Папка data/notes/ не найдена")

# Инициализация истории чата
if "messages" not in st.session_state:
    st.session_state.messages = []

# Вкладки
tab1, tab2, tab3 = st.tabs(["💬 Чат", "📝 Дневник выгорания", "📊 Оценка"])

with tab1:
    if not st.session_state.messages:
        st.write("Привет! Я помогу разобраться в когнитивных искажениях. Задай вопрос или выбери пример:")
        col1, col2, col3, col4 = st.columns(4)
        if col1.button("Что такое катастрофизация?"):
            st.session_state.messages.append({"role": "user", "content": "Что такое катастрофизация?"})
            st.rerun()
        if col2.button("Приведи пример стереотипизации"):
            st.session_state.messages.append({"role": "user", "content": "Приведи пример стереотипизации"})
            st.rerun()
        if col3.button("Как работает эффект ореола?"):
            st.session_state.messages.append({"role": "user", "content": "Как работает эффект ореола?"})
            st.rerun()
        if col4.button("Что такое критическое мышление?"):
            st.session_state.messages.append({"role": "user", "content": "Что такое критическое мышление?"})
            st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ваш вопрос:"):
        if not ollama_available:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                st.warning("Это демо-версия интерфейса. Полноценная работа агентов доступна только при локальном запуске с Ollama.")
        else:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Агенты думают..."):
                    try:
                        result = run_pipeline(prompt, selected_model)
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.markdown("**1. Ответчик**")
                            st.write(result["answer"])
                            if st.session_state.get("show_steps", True):
                                with st.expander("🔧 Шаги"):
                                    for step in result["answer_steps"]:
                                        st.write(f"Шаг {step['step']}")
                                        for tc in step["tool_calls"]:
                                            st.code(f"{tc['name']}({tc['args']})\n→ {tc['result']}")
                        with col2:
                            st.markdown("**2. Критик**")
                            st.write(result["critique"])
                        with col3:
                            st.markdown("**3. Корректор**")
                            st.write(result["final"])
                            if result["changed"]:
                                st.success("Корректор улучшил ответ")
                            else:
                                st.info("Критик не нашёл проблем")
                            if st.session_state.get("use_judge", True) and "judge" in result:
                                st.metric("Оценка судьи", f"{result['judge']['score']}/10")
                                st.caption(result["judge"]["reason"])
                        st.session_state.messages.append({"role": "assistant", "content": result["final"]})
                    except Exception as e:
                        st.error(f"Произошла ошибка: {str(e)}")

with tab2:
    st.write("Здесь вы можете вести дневник своего эмоционального состояния.")
    note = st.text_area("Запишите свои мысли:", height=200)
    if st.button("Сохранить запись"):
        st.success("Запись сохранена локально (демо).")

with tab3:
    if not ollama_available:
        st.info("Оценка доступна только при локальном запуске. См. README.")
    else:
        st.write("Прогон тестовых вопросов через пайплайн.")
        if st.button("Прогнать все"):
            try:
                with open('test_questions.json', 'r', encoding='utf-8') as f:
                    questions = json.load(f)
                results = []
                progress_bar = st.progress(0)
                for i, q in enumerate(questions):
                    res = run_pipeline(q["question"], selected_model)
                    results.append({
                        "Вопрос": q["question"],
                        "Найден": q["expected_keywords"][0] in res["final"],
                        "Критик нашёл": "Проблем не найдено" not in res["critique"],
                        "Корректор изменил": res["changed"],
                        "Оценка судьи": res["judge"]["score"]
                    })
                    progress_bar.progress((i + 1) / len(questions))
                df = pd.DataFrame(results)
                st.dataframe(df)
                avg_score = df["Оценка судьи"].mean()
                critic_pct = df["Критик нашёл"].mean() * 100
                st.metric("Средняя оценка", f"{avg_score:.1f}/10")
                st.metric("Доля случаев, где Критик нашёл проблемы", f"{critic_pct:.0f}%")
            except Exception as e:
                st.error(f"Ошибка при прогоне: {str(e)}")