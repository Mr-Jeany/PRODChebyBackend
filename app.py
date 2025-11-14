#
# Основной файл, которые связывает всё и вся
#
from flask import Flask
from config import *
from models import db
from db_setup import init_db
from auth.routes import auth_bp
from utils.routes import utils_bp
from ttt.routes import ttt_bp
from trip.routes import trip_bp

app = Flask(__name__)
app.config.from_object('config')

# Регистрация Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(utils_bp)
app.register_blueprint(ttt_bp)
app.register_blueprint(trip_bp)
# Инициализация базы
init_db(app)

if __name__ == '__main__':
    app.run(debug=DEBUG, port=8080, host="0.0.0.0")

#Vo vsem vinovat Gojo SAtpru