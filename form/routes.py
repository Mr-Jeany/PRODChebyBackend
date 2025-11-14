from flask import Flask, request, jsonify, Blueprint
from datetime import datetime

from auth.helpers import require_auth

form_bp = Blueprint('form', __name__, url_prefix='/api/form')

app = Flask(__name__)

# Будет в бд
trips = {}
current_id = 0

@require_auth
@app.route('/api/trips', methods=['POST'])
def create_trip():
    global current_id

    data = request.get_json()

    required_fields = ['start_date', 'end_date', 'destination', 'travelers']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400

    trip_id = current_id
    current_id += 1

    trips[trip_id] = {
        'trip_id': trip_id,
        'created_at': datetime.now().isoformat(),
        'start_date': data['start_date'],
        'end_date': data['end_date'],
        'destination': {
            # 'is_abroad': destination.get('is_abroad'),
            # 'country': destination.get('country', ''),
            # 'city': destination.get('city', '')
        },
        'travelers': {
        #     'composition': travelers.get('composition'),
        #     'has_children': travelers.get('has_children'),
        #     'children_ages': travelers.get('children_ages', [])
        },
        'transport_type': data.get('transport_type', ''),  # опционально
        'destination_timezone': data.get('destination_timezone', '')  # опционально
    }

    # Генерация чеклиста на основе ВСЕХ данных (включая значения по умолчанию)
    checklist = generate_checklist(trips[trip_id])

    return jsonify({
        'trip_id': trip_id,
        'message': 'Анкета поездки успешно создана',
        'checklist_preview': checklist[:3]
    }), 201

@app.route('/api/trips/<int:trip_id>', methods=['GET'])
def get_trip(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return jsonify({'error': 'Trip not found'}), 404

    return jsonify(trip)


def generate_checklist(trip_data):
    """Заглушка для генерации чеклиста на основе анкеты"""
    # Здесь будет сложная логика генерации задач
    base_tasks = [
        {"task": "Онлайн-регистрация на рейс", "due_date": trip_data['start_date']},
        {"task": "Проверить загранпаспорт", "due_date": trip_data['start_date']}
    ]

    if trip_data.get('destination', {}).get('is_abroad'):
        base_tasks.append({"task": "Активировать роуминг или купить eSIM", "due_date": trip_data['start_date']})

    if trip_data.get('travelers', {}).get('has_children'):
        base_tasks.append({"task": "Собрать развлечения для детей в дорогу", "due_date": trip_data['start_date']})

    return base_tasks


if __name__ == '__main__':
    app.run(debug=True)