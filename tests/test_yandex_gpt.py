import pytest
import json
from yandex_gpt import get_gpt_tasks


def test_get_gpt_tasks_success(monkeypatch):
    """GPT возвращает валидный JSON внутри текста"""

    fake_response = """
    Вот ваш ответ:

    {
        "checklist": [
            {
                "category": "base",
                "title": "Check",
                "description": "Desc",
                "date_time": "2025-01-01",
                "importance": "high"
            }
        ]
    }

    Спасибо!
    """

    def fake_answer(sprompt, uprompt):
        return fake_response

    # Подменяем внешнюю функцию
    monkeypatch.setattr("yandex_gpt.get_answer", fake_answer)

    result = get_gpt_tasks("some input")

    assert isinstance(result, dict)
    assert "checklist" in result
    assert len(result["checklist"]) == 1


def test_get_gpt_tasks_with_wrapped_json(monkeypatch):
    fake_response = """
    Бла-бла-бла
    --- start ---
    {
        "checklist": []
    }
    --- end ---
    """

    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: fake_response
    )

    result = get_gpt_tasks("info")
    assert "checklist" in result
    assert isinstance(result["checklist"], list)


def test_get_gpt_tasks_no_json(monkeypatch):
    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: "я текст без json"
    )

    with pytest.raises(ValueError) as e:
        get_gpt_tasks("data")

    assert "No JSON found" in str(e.value)


def test_get_gpt_tasks_invalid_json(monkeypatch):
    fake_bad_json = """
    {
        "checklist": [
            {"category": "base", }   // <-- сломано
        ]
    }
    """

    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: fake_bad_json
    )

    with pytest.raises(ValueError) as e:
        get_gpt_tasks("info")

    assert "Invalid JSON" in str(e.value)


def test_get_gpt_tasks_extracts_first_json(monkeypatch):
    fake_response = """
    какой-то текст
    { "valid": true }
    """

    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: fake_response
    )

    result = get_gpt_tasks("info")

    assert result == {"valid": True}

