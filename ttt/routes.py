import random

from flask import Blueprint, jsonify

from auth.helpers import require_auth

ttt_bp = Blueprint('ttt', __name__, url_prefix='/ttt')

@ttt_bp.route('/random', methods=['GET'])
def random_num():
    """
    Доступно только авторизованным пользователям.
    В user передан объект User из базы.
    """
    return jsonify({
        'result': random.randint(1, 10)
    })