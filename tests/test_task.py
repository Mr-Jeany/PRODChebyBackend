import pytest
from app import app
from models import db
from models import User, UserToken, Trip, Task
from werkzeug.security import generate_password_hash
from auth.helpers import generate_token
from datetime import datetime, timedelta
from unittest.mock import patch


@pytest.fixture
def client():
    """Изолированная тестовая среда."""
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["PROPAGATE_EXCEPTIONS"] = True

    with app.test_client() as c:
        with app.app_context():
            db.create_all()
        yield c
        with app.app_context():
            db.drop_all()


def create_user_and_token(name="Alice", phone="79991234567", password="password123"):
    """Создаёт пользователя + валидный токен. Возвращает user_id, token."""
    user = User(
        name=name,
        phone=phone,
        password_hash=generate_password_hash(password)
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

    return user.id, token.token


def auth_header(t):
    return {"Authorization": f"Bearer {t}"}


def create_trip(user_id):
    """Создаёт поездку и возвращает trip_id."""
    trip = Trip(
        user_id=user_id,
        start_date="2025-01-01",
        end_date="2025-01-10",
        foreign_country=False,
        city="London",
        people="2",
        transport="train"
    )
    db.session.add(trip)
    db.session.commit()
    return trip.id


# ----------------------------------------------------------------------
#                           TEST: CREATE TASK
# ----------------------------------------------------------------------

def test_create_task(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

    response = client.post("/api/task/", json={
        "trip_id": trip_id,
        "category": "base",
        "title": "Book hotel",
        "description": "book a hotel",
        "date_time": "2025-01-05T00:00:00",
        "importance": "high",
        "status": "pending"
    }, headers=auth_header(token))

    data = response.get_json()
    assert response.status_code == 201
    assert "task_id" in data


# ----------------------------------------------------------------------
#                         TEST: GET TASK SUCCESS
# ----------------------------------------------------------------------

def test_get_task_success(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Pack",
            description="Pack things",
            date_time=datetime.utcnow(),
            importance="medium",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.get(f"/api/task/{task_id}", headers=auth_header(token))
    data = response.get_json()

    assert response.status_code == 200
    assert data["title"] == "Pack"


# ----------------------------------------------------------------------
#                       TEST: TASK FORBIDDEN
# ----------------------------------------------------------------------

def test_get_task_forbidden(client):
    with app.app_context():
        user1_id, token1 = create_user_and_token("Alice", "70001111111")
        user2_id, token2 = create_user_and_token("Bob", "70002222222")

        trip_id = create_trip(user1_id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="Do smth",
            date_time=datetime.utcnow(),
            importance="low",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.get(f"/api/task/{task_id}", headers=auth_header(token2))
    assert response.status_code == 403


# ----------------------------------------------------------------------
#                        TEST: COMPLETE TASK
# ----------------------------------------------------------------------

def test_complete_task(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="ok",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.put(f"/api/task/{task_id}/complete", headers=auth_header(token))
    data = response.get_json()

    assert response.status_code == 200
    assert data["task"]["status"] == "completed"


# ----------------------------------------------------------------------
#                         TEST: POSTPONE TASK
# ----------------------------------------------------------------------

def test_postpone_task(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="ok",
            date_time=datetime(2025, 1, 5),
            importance="medium",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.put(
        f"/api/task/{task_id}/postpone",
        headers=auth_header(token),
        json={"new_date_time": "2025-01-08T00:00:00"}
    )

    data = response.get_json()
    assert response.status_code == 200
    assert data["task"]["status"] == "postponed"


# ----------------------------------------------------------------------
#                       TEST: IRRELEVANT TASK
# ----------------------------------------------------------------------

def test_irrelevant_task(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Do",
            description="ok",
            date_time=datetime.utcnow(),
            importance="low",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.put(f"/api/task/{task_id}/irrelevant", headers=auth_header(token))
    data = response.get_json()

    assert response.status_code == 200
    assert data["task"]["status"] == "irrelevant"


# ----------------------------------------------------------------------
#                           TEST: DELETE TASK
# ----------------------------------------------------------------------

def test_delete_task(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        task = Task(
            trip_id=trip_id,
            category="base",
            title="Delete",
            description="delete me",
            date_time=datetime.utcnow(),
            importance="low",
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    response = client.delete(f"/api/task/{task_id}", headers=auth_header(token))
    data = response.get_json()

    assert response.status_code == 200
    assert data["task_id"] == task_id


# ----------------------------------------------------------------------
#                  TEST: FILTERS
# ----------------------------------------------------------------------

def test_get_tasks_with_filters(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        t1 = Task(
            trip_id=trip_id,
            category="base",
            title="A",
            description="A",
            date_time=datetime.utcnow(),
            importance="high",
            status="pending"
        )

        t2 = Task(
            trip_id=trip_id,
            category="base",
            title="B",
            description="B",
            date_time=datetime.utcnow(),
            importance="low",
            status="completed"
        )

        db.session.add_all([t1, t2])
        db.session.commit()

    response = client.get(
        f"/api/task/trip/{trip_id}?status=pending",
        headers=auth_header(token)
    )

    data = response.get_json()
    assert response.status_code == 200
    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["status"] == "pending"


# ----------------------------------------------------------------------
#                  TEST: NOTIFICATION TASKS
# ----------------------------------------------------------------------

def test_task_notifications(client):
    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

        today = datetime.utcnow()
        next_week = today + timedelta(days=3)

        t1 = Task(
            trip_id=trip_id,
            category="base",
            title="Now",
            description="Now",
            date_time=today,
            importance="medium",
            status="pending"
        )

        t2 = Task(
            trip_id=trip_id,
            category="base",
            title="Soon",
            description="Soon",
            date_time=next_week,
            importance="high",
            status="pending"
        )

        db.session.add_all([t1, t2])
        db.session.commit()

    response = client.get(
        f"/api/task/trip/{trip_id}/notification",
        headers=auth_header(token)
    )
    data = response.get_json()

    assert data["summary"]["today_count"] == 1
    assert data["summary"]["important_week_count"] == 1


# ----------------------------------------------------------------------
#              TEST: GPT GENERATION (MOCKED)
# ----------------------------------------------------------------------

@patch("tasks.routes.get_gpt_tasks")
def test_generate_gpt_tasks(mock_gpt, client):
    mock_gpt.return_value = {
        "checklist": [
            {
                "category": "base",
                "title": "Check passport",
                "description": "Verify passport validity",
                "date_time": "2025-01-01",
                "importance": "high"
            }
        ]
    }

    with app.app_context():
        user_id, token = create_user_and_token()
        trip_id = create_trip(user_id)

    response = client.post(
        f"/api/task/trip/{trip_id}/generate",
        headers=auth_header(token)
    )

    data = response.get_json()

    assert response.status_code == 201
    assert data["total_created"] == 1
    assert len(data["generated_tasks"]) == 1
