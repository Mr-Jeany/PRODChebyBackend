import pytest
from datetime import datetime, timedelta
from types import SimpleNamespace

from tasks.routes import (
    generate_fallback_checklist,
    generate_gpt_checklist,
    calculate_task_date,
)


def make_trip(
    start_date="2025-01-10",
    end_date="2025-01-20",
    foreign=False,
    people="2",
    city="Paris",
    transport="plane",
):
    return SimpleNamespace(
        start_date=start_date,
        end_date=end_date,
        foreign_country=foreign,
        people=people,
        city=city,
        transport=transport,
        created_at=datetime(2025, 1, 1)
    )


def test_fallback_basic_tasks_exist():
    trip = make_trip()

    tasks = generate_fallback_checklist(trip)

    assert isinstance(tasks, list)
    assert len(tasks) >= 3

    required_keys = {"category", "title", "description", "date_time", "importance"}

    for t in tasks:
        assert required_keys.issubset(t.keys())


def test_fallback_foreign_additional_tasks():
    trip = make_trip(foreign=True)

    tasks = generate_fallback_checklist(trip)

    categories = [t["category"] for t in tasks]
    assert "communication" in categories
    assert "documents" in categories


def test_fallback_family_additional_tasks():
    trip = make_trip(people="family")

    tasks = generate_fallback_checklist(trip)

    titles = [t["title"] for t in tasks]
    assert "Детские принадлежности" in titles


def test_fallback_season_summer():
    trip = make_trip(start_date="2025-07-15")

    tasks = generate_fallback_checklist(trip)

    titles = [t["title"] for t in tasks]
    assert "Защита от солнца" in titles


def test_fallback_season_winter():
    trip = make_trip(start_date="2025-01-15")

    tasks = generate_fallback_checklist(trip)

    titles = [t["title"] for t in tasks]
    assert "Теплая одежда" in titles


def test_fallback_transport_plane():
    trip = make_trip(transport="plane")

    tasks = generate_fallback_checklist(trip)

    titles = [t["title"] for t in tasks]
    assert "Подготовить ручную кладь" in titles


def test_generate_gpt_checklist_success(monkeypatch):
    """GPT возвращает нормальный JSON"""
    fake_response = {
        "checklist": [
            {
                "category": "base",
                "title": "Test",
                "description": "Desc",
                "date_time": "2025-01-01",
                "importance": "high"
            }
        ]
    }

    def fake_gpt(prompt):
        return fake_response

    monkeypatch.setattr("tasks.routes.get_gpt_tasks", fake_gpt)

    trip = make_trip()
    response = generate_gpt_checklist(trip)

    assert response == fake_response
    assert len(response["checklist"]) == 1


def test_generate_gpt_checklist_fallback(monkeypatch):
    def fake_gpt_fail(prompt):
        raise Exception("GPT offline")

    monkeypatch.setattr("tasks.routes.get_gpt_tasks", fake_gpt_fail)

    trip = make_trip()
    tasks = generate_gpt_checklist(trip)

    assert isinstance(tasks, list)
    assert len(tasks) > 0


def test_calculate_task_date_basic():
    today = datetime.utcnow().date()
    start = datetime.utcnow() + timedelta(days=30)

    result = calculate_task_date(percentage=50, start_date=start, trip_duration=10)

    assert result < start

    assert result.date() >= today


def test_calculate_task_date_never_future():
    start = datetime.utcnow() + timedelta(days=2)

    d = calculate_task_date(100, start, 10)

    assert d.date() <= start.date()


def test_calculate_task_date_not_before_today():
    start = datetime.utcnow() + timedelta(days=1)

    result = calculate_task_date(100, start, 10)

    assert result.date() >= datetime.utcnow().date()
