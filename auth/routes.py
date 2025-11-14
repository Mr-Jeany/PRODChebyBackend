#
# Пути регистрации и логина в систему
#

from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from models import db, User, UserToken
from .helpers import is_valid_email, is_valid_phone, generate_token

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()

    # Валидация
    if len(name) < 2:
        return jsonify({'success': False, 'message': 'Имя должно содержать минимум 2 символа'}), 400
    if not phone:
        return jsonify({'success': False, 'message': 'Телефон обязателен'}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Пароль должен содержать минимум 6 символов'}), 400

    if not is_valid_phone(phone):
        return jsonify({'success': False, 'message': 'Неверный формат телефона'}), 400

    if User.query.filter_by(phone=phone).first():
        return jsonify({'success': False, 'message': 'Телефон уже используется'}), 400

    password_hash = generate_password_hash(password)
    new_user = User(
        name=name,
        phone=phone,
        password_hash=password_hash
    )
    db.session.add(new_user)
    db.session.commit()

    token = generate_token()
    expires_at = datetime.utcnow() + timedelta(days=30)
    user_token = UserToken(user_id=new_user.id, token=token, expires_at=expires_at)
    db.session.add(user_token)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Пользователь зарегистрирован', 'token': token})

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()

    if not phone:
        return jsonify({'success': False, 'message': 'Телефон и пароль обязательны'}), 400

    user = None
    if is_valid_phone(phone):
        user = User.query.filter_by(phone=phone).first()
    else:
        return jsonify({'success': False, 'message': 'Неверный формат телефона'}), 400

    if not user:
        return jsonify({'success': False, 'message': 'Пользователь не найден'}), 401
    if not check_password_hash(user.password_hash, password):
        return jsonify({'success': False, 'message': 'Неверный пароль'}), 401
    if not user.is_active:
        return jsonify({'success': False, 'message': 'Аккаунт заблокирован'}), 401

    token = generate_token()
    expires_at = datetime.utcnow() + timedelta(days=30)
    user_token = UserToken(user_id=user.id, token=token, expires_at=expires_at)
    db.session.add(user_token)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Успешная авторизация', 'token': token})