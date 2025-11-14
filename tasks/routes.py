import traceback

from flask import Flask, request, jsonify, Blueprint
from datetime import datetime
from typing import Dict, List, Any
from auth.helpers import require_auth
import random

from models import db, Task

trip_bp = Blueprint('trip', __name__, url_prefix='/api/trip')

@trip_bp.route('/', methods=['POST'])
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