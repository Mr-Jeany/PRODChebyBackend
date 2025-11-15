
import traceback
from flask import Flask, request, jsonify, Blueprint
from datetime import datetime, timedelta
from typing import Dict, List, Any
from sqlalchemy import case

from auth.helpers import require_auth
from trip.routes import Trip, get_season
import random
from yandex_gpt import YandexGPTClient
from models import db, Task, StaticTask

task_bp = Blueprint('task', __name__, url_prefix='/api/task')

TASK_STATUSES = {
    'pending': 'ожидает',
    'completed': 'выполнено',
    'postponed': 'отложено',
    'irrelevant': 'неактуально'
}

# Промпт для генерации задач через YandexGPT
CHECKLIST_PROMPT_TEMPLATE = """
На основе данных о поездке создай персонализированный чеклист задач. 

ДАННЫЕ О ПОЕЗДКЕ:
- Дата начала: {start_date}
- Дата окончания: {end_date}
- Направление: {city}, {country_type}
- Состав: {people_count} человек, {children_info}
- Транспорт: {transport}
- Сезон: {season}

СФОРМИРУЙ ЧЕКЛИСТ с задачами, которые должны быть выполнены ДО начала поездки.

ФОРМАТ ОТВЕТА - строго JSON:
{{
  "checklist": [
    {{
      "category": "base|documents|health|communication|clothing|booking|children|other",
      "title": "Краткое название задачи",
      "description": "Подробное описание что нужно сделать",
      "date_time": "YYYY-MM-DD",
      "importance": "low|medium|high"
    }}
  ]
}}

ПРАВИЛА:
1. Каждая задача должна иметь реалистичный срок выполнения (date_time) ДО даты начала поездки
2. Учитывай:
   - Заграничная поездка или нет ({country_type})
   - Сезон ({season}) 
   - Наличие детей ({has_children})
   - Тип транспорта ({transport})
   - Время на подготовку (от сегодня до начала поездки)
3. Категории:
   - base: основные задачи (регистрация, упаковка)
   - documents: документы, визы, страховки
   - health: аптечка, лекарства, прививки
   - communication: связь, интернет
   - clothing: одежда по сезону
   - booking: бронирования, билеты
   - children: детские вопросы
   - other: прочее
4. Важность (importance):
   - high: критически важные задачи (документы, деньги)
   - medium: важные, но не критические
   - low: желательные задачи

Сгенерируй 8-12 актуальных задач, распределенных по времени. Не включай задачи, которые уже неактуальны.
"""


@task_bp.route('/<int:task_id>', methods=['GET'])
@require_auth
def get_task(user, task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    if user.id == task.trip.user.id:
        return jsonify(task.to_dict())
    else:
        return jsonify({'error': 'You have no permission to view this task'}), 403


@task_bp.route('/', methods=['POST'])
@require_auth
def create_task(user):
    data = request.get_json()

    required_fields = ['trip_id', 'category', 'title', 'description', 'date_time', 'importance', 'status']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400

    new_task = Task(
        trip_id=data.get('trip_id'),
        category=data.get('category'),
        title=data.get('title'),
        description=data.get('description'),
        date_time=data.get('date_time'),
        importance=data.get('importance'),
        status=data.get('status')
    )

    db.session.add(new_task)
    db.session.commit()

    task_id = new_task.id

    return jsonify({
        'task_id': task_id,
        'message': 'Задача для подготовки к поездке успешно создана',
    }), 201


def generate_gpt_checklist(trip: Trip) -> List[Dict]:
    """
    Генерирует чеклист через YandexGPT или использует fallback
    """
    try:
        # Подготовка данных для промпта
        has_children = trip.people == 'family'
        children_info = "с детьми" if has_children else "без детей"
        country_type = "заграничная" if trip.foreign_country else "внутренняя"
        people_count = 1 if trip.people == 'alone' else (2 if trip.people == 'partner' else 4)

        # Безопасное получение сезона
        if hasattr(trip.start_date, 'strftime'):
            season = get_season(trip.start_date.strftime('%Y-%m-%d'))
        else:
            season = get_season(trip.start_date)

        # Формируем промпт
        prompt = CHECKLIST_PROMPT_TEMPLATE.format(
            start_date=trip.start_date.strftime('%Y-%m-%d') if hasattr(trip.start_date,
                                                                       'strftime') else trip.start_date,
            end_date=trip.end_date.strftime('%Y-%m-%d') if hasattr(trip.end_date, 'strftime') else trip.end_date,
            city=trip.city,
            country_type=country_type,
            people_count=people_count,
            children_info=children_info,
            transport=trip.transport,
            season=season,
            has_children=has_children
        )

        gpt_client: YandexGPTClient = YandexGPTClient()
        response = gpt_client.complete(prompt)

        if gpt_client.validate_checklist_format(response):
            return response["checklist"]
        else:
            print("Invalid checklist format from YandexGPT, using fallback")
            return generate_fallback_checklist(trip)

    except Exception as e:
        print(f"GPT generation failed: {str(e)}")
        import traceback
        traceback.print_exc()
        # Используем fallback в случае ошибки
        return generate_fallback_checklist(trip)

def generate_fallback_checklist(trip: Trip) -> List[Dict]:
    """Резервный чеклист если YandexGPT недоступен"""
    try:
        base_tasks = []

        # Безопасное преобразование дат
        if hasattr(trip.start_date, 'strftime'):
            start_date = trip.start_date
        else:
            start_date = datetime.strptime(trip.start_date, '%Y-%m-%d')

        today = datetime.now()

        # Базовые задачи для всех поездок
        base_tasks.extend([
            {
                "category": "documents",
                "title": "Проверить документы",
                "description": "Убедиться в наличии и действительности всех необходимых документов",
                "date_time": (today + timedelta(days=1)).strftime('%Y-%m-%d'),
                "importance": "high"
            },
            {
                "category": "booking",
                "title": "Онлайн-регистрация",
                "description": "Пройти онлайн-регистрацию на рейс/поезд",
                "date_time": (start_date - timedelta(days=1)).strftime('%Y-%m-%d'),
                "importance": "high"
            },
            {
                "category": "base",
                "title": "Собрать вещи",
                "description": "Подготовить основную сумку или чемодан",
                "date_time": (start_date - timedelta(days=2)).strftime('%Y-%m-%d'),
                "importance": "medium"
            }
        ])

        # Задачи для заграничных поездок
        if trip.foreign_country:
            base_tasks.extend([
                {
                    "category": "communication",
                    "title": "Настроить связь за границей",
                    "description": "Активировать роуминг или купить eSIM для интернета",
                    "date_time": (today + timedelta(days=3)).strftime('%Y-%m-%d'),
                    "importance": "medium"
                },
                {
                    "category": "documents",
                    "title": "Проверить визы",
                    "description": "Убедиться в наличии действующих виз для всех участников",
                    "date_time": (today + timedelta(days=2)).strftime('%Y-%m-%d'),
                    "importance": "high"
                }
            ])

        # Задачи если есть дети
        if trip.people == 'family':
            base_tasks.append({
                "category": "children",
                "title": "Детские принадлежности",
                "description": "Собрать детские вещи, лекарства и развлечения для поездки",
                "date_time": (start_date - timedelta(days=3)).strftime('%Y-%m-%d'),
                "importance": "medium"
            })

        # Сезонные задачи
        season = get_season(trip.start_date)
        if season == "summer":
            base_tasks.append({
                "category": "clothing",
                "title": "Защита от солнца",
                "description": "Подготовить SPF крем, головные уборы и солнцезащитные очки",
                "date_time": (start_date - timedelta(days=3)).strftime('%Y-%m-%d'),
                "importance": "medium"
            })
        elif season == "winter":
            base_tasks.append({
                "category": "clothing",
                "title": "Теплая одежда",
                "description": "Подготовить термобелье, теплую одежду и аксессуары",
                "date_time": (start_date - timedelta(days=3)).strftime('%Y-%m-%d'),
                "importance": "medium"
            })

        # Транспортные задачи
        if trip.transport == 'plane':
            base_tasks.append({
                "category": "base",
                "title": "Подготовить ручную кладь",
                "description": "Собрать вещи, которые понадобятся во время полета",
                "date_time": (start_date - timedelta(days=1)).strftime('%Y-%m-%d'),
                "importance": "medium"
            })

        print(f"Generated {len(base_tasks)} fallback tasks")
        return base_tasks

    except Exception as e:
        print(f"Error in fallback checklist: {str(e)}")
        import traceback
        traceback.print_exc()
        return []  # Возвращаем пустой список вместо ошибки


@task_bp.route('/trip/<int:trip_id>/generate', methods=['POST'])
@require_auth
def generate_tasks(user, trip_id):
    try:
        trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
        if not trip:
            return jsonify({'error': 'Trip not found or access denied'}), 404

        print(f"Generating tasks for trip: {trip.id}, user: {user.id}")

        # Генерируем задачи
        gpt_tasks = generate_gpt_checklist(trip)

        print(f"Received {len(gpt_tasks)} tasks from generator")

        generated_tasks = []

        for gpt_task in gpt_tasks:
            # Проверяем, что gpt_task является словарем
            if not isinstance(gpt_task, dict):
                print(f"Skipping invalid task (not a dict): {gpt_task}")
                continue

            # Проверяем обязательные поля
            required_fields = ['title', 'category', 'description', 'date_time', 'importance']
            if not all(field in gpt_task for field in required_fields):
                print(f"Skipping task with missing fields: {gpt_task}")
                continue

            # Создаем задачу для поездки
            new_task = Task(
                trip_id=trip_id,
                category=gpt_task['category'],
                title=gpt_task['title'],
                description=gpt_task['description'],
                date_time=datetime.strptime(gpt_task['date_time'], '%Y-%m-%d'),
                importance=gpt_task['importance'],
                status='pending'
            )

            db.session.add(new_task)
            generated_tasks.append({
                'title': gpt_task['title'],
                'category': gpt_task['category'],
                'scheduled_date': gpt_task['date_time'],
                'importance': gpt_task['importance']
            })

        # Коммитим все созданные задачи
        db.session.commit()

        def safe_date_conversion(date_obj):
            """Безопасно преобразует дату в datetime объект"""
            if isinstance(date_obj, datetime):
                return date_obj
            elif isinstance(date_obj, str):
                try:
                    return datetime.strptime(date_obj, '%Y-%m-%d')
                except ValueError:
                    return datetime.fromisoformat(date_obj)
            else:
                raise ValueError(f"Unsupported date type: {type(date_obj)}")

        end_date = safe_date_conversion(trip.end_date)
        start_date = safe_date_conversion(trip.start_date)

        return jsonify({
            'message': f'Successfully generated {len(generated_tasks)} tasks',
            'generated_tasks': generated_tasks,
            'total_created': len(generated_tasks),
            'trip_duration_days': (end_date - start_date).days
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"Task generation failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Task generation failed: {str(e)}'}), 500
def calculate_task_date(percentage: int, start_date: datetime, trip_duration: int) -> datetime:
    preparation_period = 14
    preparation_start = start_date - timedelta(days=preparation_period)
    days_from_start = int((100 - percentage) * preparation_period / 100)
    task_date = preparation_start + timedelta(days=days_from_start)

    if task_date >= start_date:
        task_date = start_date - timedelta(days=1)

    today = datetime.utcnow().date()
    if task_date.date() < today:
        task_date = datetime.combine(today, datetime.min.time())

    return task_date


# Остальные методы остаются без изменений
@task_bp.route('/<int:task_id>/complete', methods=['PUT'])
@require_auth
def complete_task(user, task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    if user.id != task.trip.user.id:
        return jsonify({'error': 'You have no permission to update this task'}), 403

    task.status = 'completed'
    db.session.commit()

    return jsonify({
        'message': 'Задача отмечена как выполненная',
        'task': task.to_dict()
    })


@task_bp.route('/<int:task_id>/postpone', methods=['PUT'])
@require_auth
def postpone_task(user, task_id):
    data = request.get_json()

    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    if user.id != task.trip.user.id:
        return jsonify({'error': 'You have no permission to update this task'}), 403

    task.status = 'postponed'

    if data and 'new_date_time' in data:
        task.date_time = datetime.fromisoformat(data['new_date_time'])

    db.session.commit()

    return jsonify({
        'message': 'Задача отложена',
        'task': task.to_dict()
    })


@task_bp.route('/<int:task_id>/irrelevant', methods=['PUT'])
@require_auth
def irrelevant_task(user, task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    if user.id != task.trip.user.id:
        return jsonify({'error': 'You have no permission to update this task'}), 403

    task.status = 'irrelevant'
    db.session.commit()

    return jsonify({
        'message': 'Задача отмечена как неактуальная',
        'task': task.to_dict()
    })


@task_bp.route('/trip/<int:trip_id>', methods=['GET'])
@require_auth
def get_tasks(user, trip_id):
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        return jsonify({'error': 'Trip not found or access denied'}), 404

    status_filter = request.args.get('status')
    date_filter = request.args.get('date')
    importance_filter = request.args.get('importance')

    base_query = Task.query.filter_by(trip_id=trip_id)

    if status_filter:
        base_query = base_query.filter_by(status=status_filter)

    if importance_filter:
        base_query = base_query.filter_by(importance=importance_filter)

    today = datetime.utcnow().date()

    if date_filter == 'today':
        base_query = base_query.filter(db.func.date(Task.date_time) == today)
    elif date_filter == 'week':
        week_end = today + timedelta(days=7)
        base_query = base_query.filter(
            db.func.date(Task.date_time) >= today,
            db.func.date(Task.date_time) <= week_end
        )
    elif date_filter == 'overdue':
        base_query = base_query.filter(db.func.date(Task.date_time) < today)

    tasks = base_query.order_by(
        Task.importance.desc(),
        Task.date_time.asc(),
    ).all()

    all_trip_tasks = Task.query.filter_by(trip_id=trip_id).all()
    stats = {
        'total': len(all_trip_tasks),
        'completed': len([t for t in all_trip_tasks if t.status == 'completed']),
        'pending': len([t for t in all_trip_tasks if t.status == 'pending']),
        'postponed': len([t for t in all_trip_tasks if t.status == 'postponed']),
        'irrelevant': len([t for t in all_trip_tasks if t.status == 'irrelevant']),
    }

    if stats['total'] > 0:
        stats['completion_rate'] = round((stats['completed'] / stats['total']) * 100, 1)
    else:
        stats['completion_rate'] = 0

    return jsonify({
        'trip': {
            'id': trip.id,
            'city': trip.city,
            'start_date': trip.start_date,
            'end_date': trip.end_date
        },
        'tasks': [task.to_dict() for task in tasks],
        'stats': stats,
        'filters': {
            'status': status_filter,
            'date': date_filter,
            'importance': importance_filter,
            'total_filtered': len(tasks)
        }
    })