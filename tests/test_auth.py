import pytest
from app import app, db
from models import User, UserToken
from werkzeug.security import generate_password_hash

@pytest.fixture
def client():
    # Тестовый клиент Flask
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'  # in-memory база
    with app.test_client() as client:
        with app.app_context():
            db.create_all()  # создаём таблицы заново для тестов
        yield client
        with app.app_context():
            db.drop_all()  # очищаем после тестов

def test_register_and_login(client):
    # ---------- Регистрация ----------
    response = client.post('/api/auth/register', json={
        "name": "Alice",
        "phone": "+79111111111",
        "password": "password123"
    })
    data = response.get_json()
    assert response.status_code == 200 or response.status_code == 201
    assert data['success'] is True
    token = data['token']
    assert token is not None

    # ---------- Логин ----------
    response = client.post('/api/auth/login', json={
        "phone": "+79111111111",
        "password": "password123"
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data['success'] is True
    login_token = data['token']
    assert login_token is not None

    # ---------- Доступ к защищённому маршруту ----------
    response = client.get('/api/utils/profile', headers={
        "Authorization": f"Bearer {login_token}"
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data['success'] is True
    assert data['name'] == "Alice"
