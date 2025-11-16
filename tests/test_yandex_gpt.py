import pytest
from yandex_gpt import get_gpt_tasks


def test_get_gpt_tasks_success(monkeypatch):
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

    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: fake_response
    )

    result = get_gpt_tasks("input")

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
    assert result["checklist"] == []


def test_get_gpt_tasks_no_json(monkeypatch):
    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: "просто текст"
    )

    with pytest.raises(ValueError) as e:
        get_gpt_tasks("data")

    assert "No JSON found" in str(e.value)


def test_get_gpt_tasks_invalid_json(monkeypatch):
    fake_bad = """
    {
        "checklist": [
            { "category": "base", }  // тра-та-та, сломано
        ]
    }
    """

    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: fake_bad
    )

    with pytest.raises(ValueError) as e:
        get_gpt_tasks("info")

    assert "Invalid JSON" in str(e.value)


def test_get_gpt_tasks_extracts_json(monkeypatch):
    fake_response = """
    какой-то текст
    { "checklist": [] }
    """

    monkeypatch.setattr(
        "yandex_gpt.get_answer",
        lambda s, u: fake_response
    )

    result = get_gpt_tasks("info")

    assert isinstance(result, dict)
    assert "checklist" in result
    assert result["checklist"] == []
