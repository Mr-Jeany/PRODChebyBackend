import pytest
from datetime import datetime, timedelta
from unittest.mock import patch

from app import app
from models import User, UserToken, Trip, Task, db
from werkzeug.security import generate_password_hash
from auth.helpers import generate_token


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
    """Создаёт пользователя с уникальным телефоном."""
    phone = "7999" + str(int(datetime.utcnow().timestamp()))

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


def create_trip(user_id):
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


# ------------------------------------------------------------
# TEST 1 — Missing prompt
# ------------------------------------------------------------

def test_generate_user_task_missing_prompt(client):
    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip(user.id)

    resp = client.post(
        f"/api/task/trip/{trip_id}/generate_user",
        json={},
        headers=auth_header(token)
    )

    assert resp.status_code == 400
    assert resp.get_json()["error"] == "Missing prompt field"


# ------------------------------------------------------------
# TEST 2 — GPT success
# ------------------------------------------------------------

@patch("tasks.routes.get_gpt_task_from_user")
def test_generate_user_task_success(mock_gpt, client):
    mock_gpt.return_value = {
        "category": "documents",
        "title": "Check passport",
        "description": "Make sure your passport is valid",
        "date_time": "2025-01-05",
        "importance": "high"
    }

    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip(user.id)

    resp = client.post(
        f"/api/task/trip/{trip_id}/generate_user",
        json={"prompt": "Создай задачу"},
        headers=auth_header(token)
    )

    data = resp.get_json()

    assert resp.status_code == 201
    assert data["message"] == "Successfully generated task"
    assert data["generated_task"]["title"] == "Check passport"

    # Check task saved
    with app.app_context():
        saved = Task.query.filter_by(trip_id=trip_id).first()
        assert saved is not None
        assert saved.title == "Check passport"


# ------------------------------------------------------------
# TEST 3 — GPT raises JSON parse error
# ------------------------------------------------------------

@patch("tasks.routes.get_gpt_task_from_user")
def test_generate_user_task_invalid_json(mock_gpt, client):
    mock_gpt.side_effect = ValueError("Invalid JSON")

    with app.app_context():
        user, token = create_user_and_token()
        trip_id = create_trip(user.id)

    resp = client.post(
        f"/api/task/trip/{trip_id}/generate_user",
        json={"prompt": "сломай меня"},
        headers=auth_header(token)
    )

    assert resp.status_code == 500
    assert "Task generation failed" in resp.get_json()["error"]


# ------------------------------------------------------------
# TEST 4 — Trip not found
# ------------------------------------------------------------

def test_generate_user_task_trip_not_found(client):
    with app.app_context():
        user, token = create_user_and_token()

    resp = client.post(
        "/api/task/trip/99999/generate_user",
        json={"prompt": "test"},
        headers=auth_header(token)
    )

    assert resp.status_code == 404
    assert resp.get_json()["error"] == "Trip not found or access denied"


# ------------------------------------------------------------
# TEST 5 — get_gpt_task_from_user extracts JSON
# ------------------------------------------------------------

@patch("yandex_gpt.get_answer")
def test_get_gpt_task_from_user_extracts_json(mock_answer):
    from tasks.routes import get_gpt_task_from_user

    mock_answer.return_value = """
    мусор...
    { "category": "base", "title": "T", "description": "D", "date_time": "2025-01-01", "importance": "low" }
    еще мусор...
    """

    result = get_gpt_task_from_user("prompt")

    assert result["category"] == "base"
    assert result["title"] == "T"


# ------------------------------------------------------------
# TEST 6 — get_gpt_task_from_user no JSON found
# ------------------------------------------------------------

@patch("yandex_gpt.get_answer")
def test_get_gpt_task_from_user_no_json(mock_answer):
    from tasks.routes import get_gpt_task_from_user

    mock_answer.return_value = "тут нет json :("

    with pytest.raises(ValueError):
        get_gpt_task_from_user("prompt")
