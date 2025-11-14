import traceback

from flask import Flask, request, jsonify, Blueprint
from datetime import datetime
from typing import Dict, List, Any
from auth.helpers import require_auth
from trip.routes import Trip
import random

from models import db, Task

task_bp = Blueprint('task', __name__, url_prefix='/api/task')

@task_bp.route('/<int:task_id>', methods=['GET'])
@require_auth
def get_task(user, task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Trip not found'}), 404

    if user.id == task.trip.user.id:
        return jsonify(task.to_dict())

    else:
        return jsonify({'error': 'You have no permission to view this trip'}), 403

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
        'trip_id': task_id,
        'message': 'Задача для подготовки к поездке успешно создана',
        # 'checklist_preview': checklist[:3]
    }), 201