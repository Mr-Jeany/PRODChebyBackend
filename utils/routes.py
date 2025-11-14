from flask import Blueprint, jsonify

from auth.helpers import require_auth

utils_bp = Blueprint('utils', __name__, url_prefix='/api/utils')

@utils_bp.route('/profile', methods=['GET'])
@require_auth
def profile(user):
    """
    Доступно только авторизованным пользователям.
    В user передан объект User из базы.
    """
    return jsonify({
        'success': True,
        'name': user.name,
        'phone': user.phone
    })