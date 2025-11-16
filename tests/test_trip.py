import datetime

import pytest
from werkzeug.security import generate_password_hash

from app import app, db
from auth.helpers import generate_token
from models import User, UserToken, Trip


@pytest.fixture
def client():
    # Переключаем на тестовую конфигурацию
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()


def create_user_and_token(name="Alice", phone="79991234567", password="password123"):
    """Создаёт пользователя + токен, возвращает (user, token)."""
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
        expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    )
    db.session.add(token)
    db.session.commit()

    return user, token.token


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------
#                TEST: CREATE TRIP
# ---------------------------------------------------------

def test_create_trip(client):
    with app.app_context():
        user, token = create_user_and_token()

    response = client.post("/api/trip/", json={
        "startDate": "2024-01-01",
        "endDate": "2024-01-10",
        "foreignCountry": False,
        "city": "Moscow",
        "people": 2,
        "transport": "car"
    }, headers=auth_header(token))

    data = response.get_json()
    assert response.status_code == 201
    assert "trip_id" in data
    assert data["message"] == "Анкета поездки успешно создана"


# ---------------------------------------------------------
#        TEST: GET TRIP SUCCESS (OWNER ACCESS)
# ---------------------------------------------------------

def test_get_trip_success(client):
    with app.app_context():
        user, token = create_user_and_token()

        trip = Trip(
            user_id=user.id,
            start_date="2024-01-01",
            end_date="2024-01-10",
            foreign_country=False,
            city="Moscow",
            people=2,
            transport="car"
        )
        db.session.add(trip)
        db.session.commit()

        trip_id = trip.id

    response = client.get(f"/api/trip/{trip_id}", headers=auth_header(token))
    data = response.get_json()

    assert response.status_code == 200
    assert data["city"] == "Moscow"
    assert int(data["people"]) == 2


# ---------------------------------------------------------
#      TEST: GET TRIP — ACCESS DENIED FOR OTHER USER
# ---------------------------------------------------------

def test_get_trip_forbidden_for_other_user(client):
    with app.app_context():
        # user1 + token
        user1, token1 = create_user_and_token("Alice", "+70001111111", "pass1")

        # user2 + token
        user2, token2 = create_user_and_token("Bob", "+70002222222", "pass2")

        # trip(user1)
        trip = Trip(
            user_id=user1.id,
            start_date="2024-02-01",
            end_date="2024-02-05",
            foreign_country=True,
            city="Berlin",
            people=1,
            transport="plane"
        )
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id

    # user2 пытается получить чужой trip
    response = client.get(f"/api/trip/{trip_id}", headers=auth_header(token2))
    data = response.get_json()

    assert response.status_code == 403
    assert "permission" in data["error"].lower()



# ---------------------------------------------------------
#        TEST: GET TRIP — NOT FOUND
# ---------------------------------------------------------

def test_get_trip_not_found(client):
    with app.app_context():
        _, token = create_user_and_token()

    response = client.get("/api/trip/99999", headers=auth_header(token))
    data = response.get_json()

    assert response.status_code == 404
    assert data["error"] == "Trip not found"
