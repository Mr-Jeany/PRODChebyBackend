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

    tripId = current_id
    current_id += 1

    trips[tripId] = {
        'tripId': tripId,
        'createdAt': datetime.now().isoformat(),
        'startDate': data['startDate'],
        'endDate': data['endDate'],
        'foreignCountry': data['foreignCountry'],
        'city': data['city'],
        'people': data['people'],
        'transport': data.get('transport')
    }

    # Генерация чеклиста на основе ВСЕХ данных (включая значения по умолчанию)
    checklist = generate_checklist(trips[tripId])

    return jsonify({
        'trip_id': tripId,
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
        ]
    },

    "sun_protection": {
        "summer": [
            "SPF 30-50 для городских прогулок",
            "Солнцезащитные очки с UV защитой",
            "Головной убор/панама"
        ],
        "spring": [
            "SPF 15-30 для умеренного солнца",
            "Увлажняющий крем с защитой",
            "Легкий головной убор"
        ],
        "winter": [
            "SPF 15 для лица (особенно в горах)",
            "Гигиеническая помада",
            "Защитный крем от ветра и мороза"
        ],
        "autumn": [
            "SPF 15-20 для переменчивой погоды",
            "Восстанавливающий крем после лета"
        ]
    },

    "etiquette": {
        "abroad": [
            "Изучить основные фразы на местном языке",
            "Узнать о местных нормах чаевых",
            "Изучить правила фотографирования",
            "Узнать о дресс-коде для посещения храмов"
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
    },

    "children_food": {
        "plane": [
            "Взять детское питание в ручную кладь",
            "Бутылочки с водой/соком для взлета/посадки",
            "Любимые нескоропортящиеся снеки",
            "Фруктовое пюре в мягкой упаковке"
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