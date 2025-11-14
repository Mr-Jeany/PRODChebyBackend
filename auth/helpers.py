import re
import secrets
from datetime import datetime
from functools import wraps
from flask import request, jsonify
from models import UserToken

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_valid_phone(phone):
    pattern = r'^(\+7|7|8)?[\s\-]?\(?[489][0-9]{2}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$'
    return re.match(pattern, phone) is not None

def generate_token():
    return secrets.token_hex(32)

def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'Токен авторизации не предоставлен'}), 401
        token = auth_header.split(' ')[1]
        user_token = UserToken.query.filter_by(token=token).first()
        if not user_token or user_token.expires_at < datetime.utcnow():
            return jsonify({'success': False, 'message': 'Недействительный токен'}), 401
        return f(user_token.user, *args, **kwargs)
    return wrapper
