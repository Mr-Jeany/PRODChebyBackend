import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SQLALCHEMY_DATABASE_URI = (
    "postgresql://produser:prodpass@prod-postgres:5432/proddb"
)
SQLALCHEMY_TRACK_MODIFICATIONS = False
DEBUG = True
