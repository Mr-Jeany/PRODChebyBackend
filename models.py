from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    tokens = db.relationship('UserToken', backref='user', lazy=True)


class UserToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    token = db.Column(db.String(64), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)


class Trip(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    start_date = db.Column(db.String(10), nullable=False)
    end_date = db.Column(db.String(10), nullable=False)
    foreign_country = db.Column(db.Boolean, nullable=False)
    city = db.Column(db.String(50), nullable=False)
    people = db.Column(db.String(20), nullable=False)
    transport = db.Column(db.String(20), nullable=False)

    user = db.relationship("User", backref="trips")

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False)
    category = db.Column(db.String(15), nullable=False)
    title = db.Column(db.String(15), nullable=False)
    description = db.Column(db.String(50), nullable=False)
    date_time = db.Column(db.DateTime, nullable=False)
    importance = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(10), nullable=False)

    trip = db.relationship("Trip", backref="tasks")

    def to_dict(self):
        return {
            'id': self.id,
            'trip_id': self.trip_id,
            'category': self.category,
            'title': self.title,
            'description': self.description,
            'date_time': self.date_time.isoformat() if self.date_time else None,
            'importance': self.importance,
            'status': self.status
        }