# db_setup.py
from models import db
from flask import Flask

def init_db(app: Flask):

    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("✅ Все таблицы успешно созданы!")
