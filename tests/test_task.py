from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from werkzeug.security import generate_password_hash

from app import app
from auth.helpers import generate_token
from models import User, UserToken, Trip, Task
from models import db

import random

@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

def create_user_and_token():
    phone = "+7999" + str(random.randint(1000000, 9999999))

    user = User(
        name="Alice",
        phone=phone,
        password_hash=generate_password_hash("pass123")
    )
    db.session.add(user)
    db.session.commit()

    token = UserToken(
        user_id=user.id,
        token=generate_token(),
        expires_at=datetime.utcnow() + timedelta(hours=1)
    )
    db.session.add(token)
    db.session.commit()

    return user, token.token



def create_trip_for_user(user_id):
    trip = Trip(
        user_id=user_id,
        start_date="2025-01-10",
        end_date="2025-01-20",
        foreign_country=True,
        city="Paris",
        people="2",
        transport="plane"
    )
    db.session.add(trip)
    db.session.commit()
    return trip.id


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}



def test_create_task(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

    response = client.post("/api/task/", json={
        "trip_id": trip_id,
        "category": "base",
        "title": "Buy tickets",
        "description": "Need to buy tickets",
        "date_time": "2025-01-05",
        "importance": "high",
        "status": "pending"
    }, headers=auth_header(token))

    data = response.get_json()
    assert response.status_code == 201
    assert "task_id" in data


def test_get_task(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Task1",
            description="Descr",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()

        task_id = task.id

    response = client.get(f"/api/task/{task_id}", headers=auth_header(token))
    assert response.status_code == 200


def test_get_task_forbidden(client):
    with app.app_context():
        user1, token1 = create_user_and_token()
        user2, token2 = create_user_and_token()

        trip_id = create_trip_for_user(user1.id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Task1",
            description="Descr",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.get(f"/api/task/{task_id}", headers=auth_header(token2))
    assert response.status_code == 403


def test_complete_task(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="Descr",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()

        task_id = task.id

    response = client.put(f"/api/task/{task_id}/complete", headers=auth_header(token))
    assert response.status_code == 200
    assert response.get_json()["task"]["status"] == "completed"


def test_postpone_task(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="Descr",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.put(
        f"/api/task/{task_id}/postpone",
        json={"new_date_time": "2025-01-05"},
        headers=auth_header(token)
    )
    data = response.get_json()
    assert response.status_code == 200
    assert data["task"]["status"] == "postponed"


def test_irrelevant_task(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="Descr",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.put(
        f"/api/task/{task_id}/irrelevant",
        headers=auth_header(token)
    )
    assert response.status_code == 200
    assert response.get_json()["task"]["status"] == "irrelevant"


def test_delete_task(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Del",
            description="Descr",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    resp = client.delete(f"/api/task/{task_id}", headers=auth_header(token))
    assert resp.status_code == 200


@patch("tasks.routes.get_gpt_tasks")
def test_generate_gpt_tasks(mock_gpt, client):
    mock_gpt.return_value = {
        "checklist": [
            {
                "category": "documents",
                "title": "Check passport",
                "description": "Verify passport validity",
                "date_time": "2025-01-05",
                "importance": "high"
            }
        ]
    }

    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

    response = client.post(
        f"/api/task/trip/{trip_id}/generate",
        headers=auth_header(token)
    )
    data = response.get_json()

    assert response.status_code == 201
    assert data["total_created"] == 1


def test_get_tasks_with_filters(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        today = datetime.utcnow()

        tasks = [
            Task(
                trip_id=trip_id,
                category="c",
                title="T1",
                description="D",
                date_time=today,
                importance="high",
                status="pending"
            ),
            Task(
                trip_id=trip_id,
                category="c",
                title="T2",
                description="D",
                date_time=today + timedelta(days=1),
                importance="low",
                status="completed"
            ),
            Task(
                trip_id=trip_id,
                category="c",
                title="T3",
                description="D",
                date_time=today - timedelta(days=3),
                importance="medium",
                status="pending"
            ),
        ]

        db.session.add_all(tasks)
        db.session.commit()

    response = client.get(
        f"/api/task/trip/{trip_id}?date=overdue",
        headers=auth_header(token)
    )
    data = response.get_json()

    assert len(data["tasks"]) == 1  # only overdue


def test_task_notifications(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip_for_user(user.id)

        now = datetime.utcnow()

        tasks = [
            Task(
                trip_id=trip_id,
                category="c",
                title="Today",
                description="D",
                date_time=now,
                importance="high",
                status="pending"
            ),
            Task(
                trip_id=trip_id,
                category="c",
                title="Important soon",
                description="D",
                date_time=now + timedelta(days=3),
                importance="high",
                status="pending"
            )
        ]
        db.session.add_all(tasks)
        db.session.commit()

    response = client.get(
        f"/api/task/trip/{trip_id}/notification",
        headers=auth_header(token)
    )
    data = response.get_json()

    assert data["summary"]["today_count"] == 1
    assert data["summary"]["important_week_count"] == 1