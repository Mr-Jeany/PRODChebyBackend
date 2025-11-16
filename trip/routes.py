import traceback
from flask import Flask, request, jsonify, Blueprint
from datetime import datetime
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

def get_season(trip_date: str) -> str:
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

@trip_bp.route('/<int:trip_id>', methods=['DELETE'])
@require_auth
def delete_trip(user, trip_id):
    trip = Trip.query.get(trip_id)
    if not trip:
        return jsonify({'error': 'trip not found'}), 404

    if user.id != trip.user.id:
        return jsonify({'error': 'You have no permission to delete this trip'}), 403

    db.session.delete(trip)
    db.session.commit()

    return jsonify({
        'message': 'Поездка успешно удалена',
        'task_id': trip_id
    })
