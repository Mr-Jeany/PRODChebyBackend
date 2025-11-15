import traceback

from flask import Flask, request, jsonify, Blueprint
from datetime import datetime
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


@task_bp.route('/<int:task_id>/status', methods=['PUT'])
@require_auth
def update_task_status(user, task_id):
    data = request.get_json()

    if not data or 'status' not in data:
        return jsonify({'error': 'Missing status field'}), 400

    new_status = data['status']

    if new_status not in TASK_STATUSES:
        return jsonify({
            'error': 'Invalid status',
            'available_statuses': list(TASK_STATUSES.keys())
        }), 400

    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    if user.id != task.trip.user.id:
        return jsonify({'error': 'You have no permission to update this task'}), 403

    db.session.commit()

    return jsonify({
        'message': f'Статус задачи обновлен на "{TASK_STATUSES[new_status]}"',
        'task': task.to_dict()
    })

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