# db_setup.py
from models import db
from flask import Flask
from config import *

def init_db(app: Flask):
    """
    Инициализация базы данных и создание всех таблиц.
    """
    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("✅ Все таблицы успешно созданы!")
