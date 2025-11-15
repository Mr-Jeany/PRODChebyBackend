# config.py
import os


class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class ProductionConfig(Config):
    """Production configuration"""
    DB_HOST = os.environ.get('DB_HOST', 'prod-postgres')
    DB_NAME = os.environ.get('DB_NAME', 'proddb')
    DB_USER = os.environ.get('DB_USER', 'admin')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'admin')
    DB_PORT = os.environ.get('DB_PORT', '5432')

    SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    # Use SQLite for testing (or a test PostgreSQL database)
    SQLALCHEMY_DATABASE_URI = os.environ.get('TEST_DATABASE_URL', 'sqlite:///:memory:')
    WTF_CSRF_ENABLED = False

config = {
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': TestingConfig
}