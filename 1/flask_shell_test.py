from app import create_app, db

app = create_app()
with app.app_context():
    db.create_all()  # Создаёт все таблицы
    print(db.metadata.tables['user'].columns.keys())  # Теперь будет работать