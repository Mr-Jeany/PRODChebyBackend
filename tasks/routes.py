import traceback

from flask import Flask, request, jsonify, Blueprint
from datetime import datetime, timedelta
from typing import Dict, List, Any

from sqlalchemy import case

from auth.helpers import require_auth
from trip.routes import Trip
import random

from models import db, Task
from models import StaticTask

task_bp = Blueprint('task', __name__, url_prefix='/api/task')

TASK_STATUSES = {
    'pending': 'ожидает',
    'completed': 'выполнено',
    'postponed': 'отложено',
    'irrelevant': 'неактуально'
}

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
def create_task():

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
        # 'checklist_preview': checklist[:3]
    }), 201


@task_bp.route('/trip/<int:trip_id>/generate', methods=['POST'])
@require_auth
def generate_tasks(user, trip_id):
    try:
        trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
        if not trip:
            return jsonify({'error': 'Trip not found or access denied'}), 404

        # Получаем параметры поездки для фильтрации
        trip_params = {
            'transport': trip.transport,  # 'plane', 'car', 'train', 'bus'
            'company': trip.company,  # 'solo', 'family', 'friends', 'couple'
            'season': trip.season,  # 'winter', 'spring', 'summer', 'autumn'
            'foreign_country': trip.foreign_country,  # 'abroad', 'domestic'
            'start_date': trip.start_date,
            'end_date': trip.end_date
        }

        # Вычисляем общую длительность поездки в днях
        trip_duration = (trip.end_date - trip.start_date).days
        if trip_duration <= 0:
            return jsonify({'error': 'Vi vse uje propustili, debili'}), 400

        base_query = StaticTask.query

        # Фильтруем статические задачи по категориям
        category_filters = [
            'base',  # Всегда добавляем базовые задачи
            trip_params['transport'],
            trip_params['company'],
            trip_params['season'],
            trip_params['foreign_country']
        ]

        # Получаем подходящие статические задачи
        static_tasks = base_query.filter(StaticTask.category.in_(category_filters)).all()

        if not static_tasks:
            return jsonify({'error': 'No template tasks found for this trip type'}), 404

        generated_tasks = []
        skipped_tasks = 0

        for static_task in static_tasks:
            # Проверяем, не существует ли уже такая задача для этой поездки
            existing_task = Task.query.filter_by(
                trip_id=trip_id,
                title=static_task.title,
                category=static_task.category
            ).first()

            if existing_task:
                skipped_tasks += 1
                continue

            # Вычисляем конкретную дату выполнения на основе процентов
            task_date = calculate_task_date(
                static_task.date_time,
                trip_params['start_date'],
                trip_duration
            )

            # Создаем задачу для поездки
            new_task = Task(
                trip_id=trip_id,
                category=static_task.category,
                title=static_task.title,
                description=static_task.description,
                date_time=task_date,
                importance=static_task.importance,
                status='pending'  # Все новые задачи начинаются как ожидающие
            )

            db.session.add(new_task)
            generated_tasks.append({
                'title': static_task.title,
                'category': static_task.category,
                'scheduled_date': task_date,
                'importance': static_task.importance
            })

        # Коммитим все созданные задачи
        db.session.commit()

        return jsonify({
            'message': f'Successfully generated {len(generated_tasks)} tasks',
            'generated_tasks': generated_tasks,
            'skipped_duplicates': skipped_tasks,
            'total_created': len(generated_tasks),
            'trip_duration_days': trip_duration
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Task generation failed: {str(e)}'}), 500


def calculate_task_date(percentage: int, start_date: datetime, trip_duration: int) -> datetime:
    # Определяем период подготовки (например, за 14 дней до поездки)
    preparation_period = 14  # дней до поездки для подготовки

    # Вычисляем дату начала подготовки
    preparation_start = start_date - timedelta(days=preparation_period)

    # Преобразуем процент в конкретный день подготовки
    # 100% = preparation_start (самый ранний срок)
    # 10% = start_date - 1 день (непосредственно перед поездкой)
    days_from_start = int((100 - percentage) * preparation_period / 100)

    # Обеспечиваем, чтобы дата была в пределах периода подготовки
    task_date = preparation_start + timedelta(days=days_from_start)

    # Гарантируем, что задача не будет запланирована после начала поездки
    if task_date >= start_date:
        task_date = start_date - timedelta(days=1)

    # Гарантируем, что задача не будет в прошлом (если поездка скоро)
    today = datetime.utcnow().date()
    if task_date.date() < today:
        task_date = datetime.combine(today, datetime.min.time())

    return task_date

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

# ОСНОВНОЙ ЭНДПОИНТ - ВСЕГДА РАБОТАЕТ С КОНКРЕТНОЙ ПОЕЗДКОЙ
@task_bp.route('/trip/<int:trip_id>', methods=['GET'])
@require_auth
def get_tasks(user, trip_id):
    # Сначала проверяем права на поездку
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        return jsonify({'error': 'Trip not found or access denied'}), 404

    status_filter = request.args.get('status')
    date_filter = request.args.get('date')  # 'today', 'week', 'overdue'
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

    importance_order = case(
        (Task.importance == 'high', 3),
        (Task.importance == 'medium', 2),
        (Task.importance == 'low', 1),
        else_=0
    )

    tasks = base_query.order_by(
        Task.importance.desc(),
        Task.date_time.asc(),
    ).all()

    # Статистика по задачам этой поездки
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
