import traceback

from flask import Flask, request, jsonify, Blueprint
from datetime import datetime, timedelta
from typing import Dict, List, Any
from auth.helpers import require_auth
from trip.routes import Trip
import random

from models import db, Task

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
    """
    Получить задачи КОНКРЕТНОЙ поездки с дополнительной фильтрацией
    Всегда работает в контексте одной поездки - никакой каши!
    """
    # Сначала проверяем права на поездку
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        return jsonify({'error': 'Trip not found or access denied'}), 404

    # Параметры фильтрации
    status_filter = request.args.get('status')
    date_filter = request.args.get('date')  # 'today', 'week', 'overdue'
    importance_filter = request.args.get('importance')

    # Базовый запрос - ВСЕГДА только для этой поездки
    base_query = Task.query.filter_by(trip_id=trip_id)

    # ПРИМЕНЯЕМ ДОПОЛНИТЕЛЬНЫЕ ФИЛЬТРЫ
    if status_filter:
        base_query = base_query.filter_by(status=status_filter)

    if importance_filter:
        base_query = base_query.filter_by(importance=importance_filter)

    # ФИЛЬТРАЦИЯ ПО ДАТЕ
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

    # СОРТИРОВКА
    tasks = base_query.order_by(
        Task.importance.desc(),  # Сначала важные
        # Task.date_time.asc(),  # Затем по дате
        # Task.created_at.asc()  # И по времени создания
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
