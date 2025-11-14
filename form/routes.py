from flask import Flask, request, jsonify, Blueprint
from datetime import datetime

from auth.helpers import require_auth
import random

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

    required_fields = ['startDate', 'endDate', 'foreignCountry', 'city', 'people', 'transport']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400

    trip_id = current_id
    current_id += 1

    trips[trip_id] = {
        'trip_id': trip_id,
        'createdAt': datetime.now().isoformat(),
        'startDate': data['startDate'],
        'endDate': data['endDate'],
        'foreignCountry': data['foreignCountry'],
        'city': data['city'],
        'people': data['people'],
        'transport': data.get('transport')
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

TIPS_DATABASE = {
    "documents": {
        "abroad": [
            "Интересно, а вас загранпаспорт с действующим сроком? Проверьте!",
            "Визы/приглашения (если требуются)"
        ],
        "domestic": [
            "Паспорт РФ или другой удостоверяющий документ",
            "Пенсионное/студенческое удостоверение (для льгот)"
        ]
    },

    "medicine": {
        "base": [
            "Обезболивающее (Нурофен, Парацетамол)",
            "Пластырь, бинт, антисептик",
            "Жаропонижающие средства"
        ],
        "with_children": [
            "Детские жаропонижающие свечи/сироп",
            "Детский пластырь с картинками",
            "Термометр",
        ],
        "summer": [
            "Средство от солнечных ожогов",
            "Препараты от теплового удара",
            "Репелленты от насекомых"
        ],
        "winter": [
            "Средства от простуды и гриппа",
            "Мази для прогревания",
            "Капли от заложенности носа"
        ]
    },
    "communication": {
        "abroad": [
            "Активировать роуминг или купить местную SIM",
            "Установить eSIM для удобства"
        ],
        "domestic": [
            "Проверить баланс мобильного счета",
            "Установить приложения такси и карт",
            "Скачать развлечения для дороги"
        ],
        "all": [
            "Power bank для зарядки устройств",
            "Универсальный адаптер для розеток",
            "Наушники для комфорта в пути"
        ]
    },

    "etiquette": {
        "abroad": [
            "Изучить основные фразы на местном языке",
            "Узнать о местных нормах чаевых",
            "Изучить правила фотографирования",
            "Узнать о дресс-коде для посещения храмов"
        ],
        "summer": [
            "Учитывать местные нормы пляжного этикета",
            "Взять скромную одежду для религиозных мест"
        ],
        "winter": [
            "Узнать о правилах поведения на горнолыжных курортах",
            "Изучить местные традиции праздников"
        ]
    },

    "season": {
        "summer": [
            "Купальник/плавки и пляжные полотенца",
            "Сандали/босоножки и удобная обувь для ходьбы",
            "Легкая куртка на вечер"
        ],
        "winter": [
            "Термобелье и теплые носки",
            "Теплая непромокаемая обувь",
            "Шапка, шарф, перчатки"
        ],
        "spring": [
            "Дождевик/зонт",
            "Слоеная одежда для переменчивой погоды",
            "Легкая шапка от ветра"
        ],
        "autumn": [
            "Ветровка или легкая куртка",
            "Зонт или дождевик",
            "Удобная обувь на случай дождя"
        ]
    }
}


def get_random_tips(tips_list: List[str], count: int = 2) -> List[str]:
    """Возвращает случайные советы из списка"""
    if len(tips_list) <= count:
        return tips_list
    return random.sample(tips_list, count)

def get_season(trip_date: str) -> str:
    """Определяет сезон по дате поездки"""
    if isinstance(trip_date, str):
        trip_date = datetime.strptime(trip_date, '%Y-%m-%d').date()

    month = trip_date.month

    if month in [12, 1, 2]:
        return "winter"
    elif month in [3, 4, 5]:
        return "spring"
    elif month in [6, 7, 8]:
        return "summer"
    else:
        return "autumn"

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