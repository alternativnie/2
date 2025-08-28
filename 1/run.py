from app import create_app

app = create_app()

if __name__ == '__main__':
    # Проверка подключения перед запуском
    with app.app_context():
        print("Проверка подключения к БД...")
        try:
            from app import db

            db.engine.connect()
            print("✅ Подключение к БД успешно!")
        except Exception as e:
            print(f"❌ Ошибка подключения: {str(e)[:200]}")  # Обрезаем длинные сообщения
            exit(1)

    app.run(debug=True)