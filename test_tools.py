# Файл с тестами для проверки работы инструментов
# Запуск: python test_tools.py

from tools import lookup_glossary, read_notes

# Тест 1: Поиск существующего термина
def test_lookup_existing_term():
    result = lookup_glossary("стереотипизация")
    assert "принадлежности к какой-то группе" in result
    print("Тест 1 пройден: поиск существующего термина работает.")

# Тест 2: Поиск несуществующего термина
def test_lookup_non_existing_term():
    result = lookup_glossary("несуществующий_термин_123")
    assert "не найден" in result
    print("Тест 2 пройден: поиск несуществующего термина возвращает ошибку.")

# Тест 3: Поиск пустой строки
def test_lookup_empty_string():
    result = lookup_glossary("")
    assert "не найден" in result
    print("Тест 3 пройден: пустой ввод обрабатывается.")

# Тест 4: Чтение существующей заметки
def test_read_existing_note():
    result = read_notes("definition")
    assert len(result) > 10  # Проверяем, что текст не пустой
    print("Тест 4 пройден: чтение существующей заметки работает.")

# Тест 5: Чтение несуществующей заметки
def test_read_non_existing_note():
    result = read_notes("несуществующая_тема")
    assert "не найдено" in result
    print("Тест 5 пройден: чтение несуществующей заметки возвращает ошибку.")

# Блок запуска всех тестов (если файл запущен напрямую)
if __name__ == "__main__":
    test_lookup_existing_term()
    test_lookup_non_existing_term()
    test_lookup_empty_string()
    test_read_existing_note()
    test_read_non_existing_note()
    print("\nВсе тесты успешно пройдены!")