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
from tasks.routes import task_bp
from flask_swagger_ui import get_swaggerui_blueprint
from flask_cors import CORS

app = Flask(__name__)
CORS(app,
    resources={r"/*": {"origins": "*"}},
    supports_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
)

SWAGGER_URL = '/apidocs'
API_URL = '/static/swagger.yaml'

swaggerui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={'app_name': "My API"}
)

app.config.from_object('config')

# Регистрация Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(utils_bp)
app.register_blueprint(ttt_bp)
app.register_blueprint(trip_bp)
app.register_blueprint(task_bp)
app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
# Инициализация базы
init_db(app)

if __name__ == '__main__':
    app.run(debug=DEBUG)

#Vo vsem vinovat Gojo Satoru