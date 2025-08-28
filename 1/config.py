import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Убираем @property и делаем обычную строку
    SECRET_KEY = os.getenv('SECRET_KEY') or 'd3b1a2c8e5f7g9h2j4k6m8n1p3q5r7s9'
    SQLALCHEMY_DATABASE_URI = (
        'postgresql://'
        f'{quote_plus(str(os.getenv("DB_USER", "postgres")))}:'
        f'{quote_plus(str(os.getenv("DB_PASSWORD", "123")))}@'
        f'{os.getenv("DB_HOST", "localhost")}:'
        f'{os.getenv("DB_PORT", "5433")}/'
        f'{os.getenv("DB_NAME", "school_app")}'
        '?client_encoding=utf8'
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'connect_args': {
            'options': '-c client_encoding=utf8'
        }
    }