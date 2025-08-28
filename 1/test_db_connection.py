import psycopg2
from urllib.parse import quote_plus
import os
from dotenv import load_dotenv

load_dotenv()


def test_connection():
    try:
        # Явно получаем параметры
        params = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": os.getenv("DB_PORT", "5433"),  # Убедитесь, что порт 5432, а не 5433!
            "dbname": os.getenv("DB_NAME", "school_app"),
            "user": os.getenv("DB_USER", "postgres"),
            "password": os.getenv("DB_PASSWORD", "123"),  # Пустой пароль, если не указан
            "connect_timeout": 3
        }

        print(f"Попытка подключения с параметрами: {params}")

        conn = psycopg2.connect(**params)
        conn.close()
        print("✅ Подключение успешно!")

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    test_connection()