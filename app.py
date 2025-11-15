# app.py
from flask import Flask
from models import db
from db_setup import init_db
from auth.routes import auth_bp
from utils.routes import utils_bp
from ttt.routes import ttt_bp
from trip.routes import trip_bp
from tasks.routes import task_bp
from flask_swagger_ui import get_swaggerui_blueprint
from flask_cors import CORS
from config import config
import os


def create_app(config_name=None):
    app = Flask(__name__)

    # Determine configuration
    if config_name:
        app.config.from_object(config[config_name])
    else:
        # Auto-detect environment
        if os.environ.get('TESTING'):
            app.config.from_object(config['testing'])
        elif os.environ.get('FLASK_ENV') == 'production':
            app.config.from_object(config['production'])
        else:
            app.config.from_object(config['testing'])

    # Initialize extensions
    CORS(app, supports_credentials=True, resources={r"/*": {"origins": "*"}})

    # Swagger configuration
    SWAGGER_URL = '/apidocs'
    API_URL = '/static/swagger.yaml'
    swaggerui_blueprint = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "My API"}
    )

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(utils_bp)
    app.register_blueprint(ttt_bp)
    app.register_blueprint(trip_bp)
    app.register_blueprint(task_bp)
    app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)

    # Initialize database
    init_db(app)

    return app


# Create application instance
app = create_app()

with app.app_context():
    from data import seed_database
    seed_database()

if __name__ == '__main__':
    app.run(debug=app.config.get('DEBUG', False))