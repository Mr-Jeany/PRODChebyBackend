import traceback

from flask import Flask, request, jsonify, Blueprint
from datetime import datetime
from typing import Dict, List, Any


from auth.helpers import require_auth
import random

from models import db, Trip

trip_bp = Blueprint('trip', __name__, url_prefix='/api/trip')

@trip_bp.route('/<int:trip_id>', methods=['GET'])
@require_auth
def get_trip(user, trip_id):
    trip = Trip.query.get(trip_id)
    print(trip)
    if not trip:
        return jsonify({'error': 'Trip not found'}), 404
    if user.id == trip.user_id:
        return jsonify(trip.to_dict())
    else:
        return jsonify({'error': 'You have no permission to view this trip'}), 403

@trip_bp.route('/all', methods=['GET'])
@require_auth
def get_user_trips(user):
    trips = Trip.query.filter_by(user_id=user.id).all()

    if not trips:
        return jsonify({'message': 'No trips found', 'trips': []})

    trips_list = []
    for trip in trips:
        trips_list.append({
            'id': trip.id,
            'city': trip.city,
            'start_date': trip.start_date.isoformat() if isinstance(trip.start_date, datetime) else trip.start_date,
            'end_date': trip.end_date.isoformat() if isinstance(trip.end_date, datetime) else trip.end_date,
            'foreign_country': trip.foreign_country,
            'transport': trip.transport
        })

    return jsonify({
        'success': True,
        'total_trips': len(trips),
        'trips': trips_list
    })

@trip_bp.route('/', methods=['POST'])
@require_auth
def create_trip(user):
    data = request.get_json()

    required_fields = ['startDate', 'endDate', 'foreignCountry', 'city', 'people', 'transport']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400

    new_trip = Trip(
        user_id=user.id,
        start_date=data.get('startDate'),
        end_date=data.get('endDate'),
        foreign_country=data.get('foreignCountry'),
        city=data.get('city'),
        people=data.get('people'),
        transport=data.get('transport')
    )

    db.session.add(new_trip)
    db.session.commit()

    trip_id = new_trip.id

    return jsonify({
        'trip_id': trip_id,
        'message': 'Анкета поездки успешно создана',
        # 'checklist_preview': checklist[:3]
    }), 201

# @trip_bp.route('/<int:trip_id>', methods=['GET'])
# def get_my_trip(trip_id):
    # trip = trips.get(trip_id)
    # if not trip:
    #     return jsonify({'error': 'Trip not found'}), 404
    #
    # return jsonify(trip)

    # trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()

TIPS_DATABASE = {
    "documents": {
        "abroad": [
            "Интересно, а ваш загранпаспорт еще действителен? Проверьте!",
        ],
        "domestic": [
            "Не забудьте паспорт РФ или другой удостоверяющий документ"
        ]
    },

    "medicine": {
        "base": [
            "Обезболивающее, пластырь, антисептик и жаропонижающее лищними не будут!"
        ],
        "with_children": [
            "Пластыри с картинками помогут вашим детям защитить свои ножки",
        ]
    },
    "communication": {
        "abroad": [
            "Активируйте роуминг или купите местную SIM, чтобы не остаться без связи"
        ],
        "domestic": [
            "А ваш баланс мобильного счета не ушел в минус? Хм..."
        ]
    },

    "sun_protection": {
        "summer": [
            "SPF 30-50 для городских прогулок и головной убор ваши спасители"
        ],
        "spring": [
            "SPF 15-30 для умеренного солнца и легкий головной убор"
        ],
        "winter": [
            "Защитный крем от ветра и мороза"
        ],
        "autumn": [
            "SPF 15-20 для переменчивой погоды"
        ]
    },

    "etiquette": {
        "abroad": [
            "Изучите правила поведения в другой стране, чтобы не было недопонимания"
        ]
    },

    "season": {
        "summer": [
            "Купальник/плавки и пляжные полотенца, вот оно - лето"
        ],
        "winter": [
            "Термобелье, теплые носки, шапка, шарф, перчатки? Хорошая идея"
        ],
        "spring": [
            "Дождевик/зонт Легкая шапка от ветра"
        ],
        "autumn": [
            "Ветровка или легкая куртка Зонт или дождевик"
        ]
    },

    "children_food": {
        "plane": [
            "Взять детское питание в ручную кладь"
        ],
        "train": [
            "Нужно взять детскую водичку и небольшой перекус. Поездка долгая!"
        ]
    }
}

@trip_bp.route('/tip', methods=['GET'])
@require_auth
def get_tip(user):
    try:
        trip_id = request.args.get('trip_id')
        if not trip_id:
            return jsonify({'error': 'Missing trip_id parameter'}), 400

        trip_id = int(trip_id)
        trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()

        if not trip:
            return jsonify({'error': 'Trip not found'}), 404

        is_abroad = trip.foreign_country  # ← исправлено
        season = get_season(trip.start_date)  # ← исправлено
        has_children = True
        transport = trip.transport

        available_categories = []

        available_categories.extend(['medicine', 'sun_protection', 'season'])

        if is_abroad:
            available_categories.extend(['documents_abroad', 'communication_abroad', 'etiquette_abroad'])
        else:
            available_categories.extend(['documents_domestic', 'communication_domestic', 'etiquette_domestic'])

        # Категории в зависимости от состава
        if has_children:
            available_categories.append('children_food')

        # Случайно выбираем категорию
        selected_category_type = random.choice(available_categories)

        # Определяем фактическую категорию и подкатегорию
        if selected_category_type == 'documents_abroad':
            tips = TIPS_DATABASE['documents']['abroad']
            category_name = 'Документы для поездки за границу'
        elif selected_category_type == 'documents_domestic':
            tips = TIPS_DATABASE['documents']['domestic']
            category_name = 'Документы для поездки по России'
        elif selected_category_type == 'communication_abroad':
            tips = TIPS_DATABASE['communication']['abroad']
            category_name = 'Связь за границей'
        elif selected_category_type == 'communication_domestic':
            tips = TIPS_DATABASE['communication']['domestic']
            category_name = 'Связь в поездке'
        elif selected_category_type == 'etiquette_abroad':
            tips = TIPS_DATABASE['etiquette']['abroad']
            category_name = 'Этикет за границей'
        elif selected_category_type == 'medicine':
            if has_children:
                # Объединяем базовые советы и детские
                all_medicine_tips = TIPS_DATABASE['medicine']['base'] + TIPS_DATABASE['medicine']['with_children']
                tips = all_medicine_tips
            else:
                tips = TIPS_DATABASE['medicine']['base']
            category_name = 'Аптечка'
        elif selected_category_type == 'sun_protection':
            tips = TIPS_DATABASE['sun_protection'][season]
            category_name = 'Защита от солнца'
        elif selected_category_type == 'season':
            tips = TIPS_DATABASE['season'][season]
            category_name = 'Одежда по сезону'
        elif selected_category_type == 'children_food':
            tips = TIPS_DATABASE['children_food'].get(transport, TIPS_DATABASE['children_food']['plane'])
            category_name = 'Питание для детей'
        else:
            # Fallback - случайная подсказка из любой категории
            all_tips = []
            for category in TIPS_DATABASE.values():
                if isinstance(category, dict):
                    for subcategory in category.values():
                        all_tips.extend(subcategory)
                else:
                    all_tips.extend(category)
            tips = all_tips
            category_name = 'Общие советы'

        # Выбираем случайную подсказку
        if tips:
            random_tip = random.choice(tips)
            # return jsonify({
            #     'success': True,
            #     'trip_id': trip_id,
            #     'category': category_name,
            #     'tip': random_tip,
            #     'trip_info': {
            #         'is_abroad': is_abroad,
            #         'season': season,
            #         'has_children': has_children,
            #         'transport': transport
            #     })
            return jsonify(
                {"tip": random_tip}
            )
        else:
            return jsonify({'error': 'No tips available for this trip'}), 404

    except Exception as e:
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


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

@trip_bp.route('/<int:trip_id>', methods=['DELETE'])
@require_auth
def delete_task(user, trip_id):
    trip = Trip.query.get(trip_id)
    if not trip:
        return jsonify({'error': 'trip not found'}), 404

    # Проверка прав
    if user.id != trip.user.id:
        return jsonify({'error': 'You have no permission to delete this trip'}), 403

    db.session.delete(trip)
    db.session.commit()

    return jsonify({
        'message': 'Поездка успешно удалена',
        'task_id': trip_id
    })
