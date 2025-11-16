import pytest
from app import app, db
from models import User, UserToken
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta


@pytest.fixture
def client():
    """Создаём чистое приложение и in-memory БД для каждого теста."""
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()


def test_register_and_login(client):
    # ---------- Регистрация ----------
    response = client.post("/api/auth/register", json={
        "name": "Alice",
        "phone": "+79111111111",
        "password": "password123"
    })

    assert response.status_code in (200, 201)
    data = response.get_json()

    assert data["success"] is True
    assert "token" in data
    token = data["token"]

    # ---------- Логин ----------
    response = client.post("/api/auth/login", json={
        "phone": "+79111111111",
        "password": "password123"
    })

    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    login_token = data["token"]

    # ---------- Доступ к защищенному профилю ----------
    response = client.get(
        "/api/utils/profile",
        headers={"Authorization": f"Bearer {login_token}"}
    )

    assert response.status_code == 200
    data = response.get_json()

    assert data["success"] is True
    assert data["name"] == "Alice"
    assert data["phone"] == "+79111111111"
