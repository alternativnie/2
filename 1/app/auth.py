from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from app.models import User
from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from app.forms import LoginForm, RegistrationForm

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))  # Если пользователь уже авторизован, перенаправляем на dashboard

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)

            # Перенаправляем всех пользователей (вне зависимости от роли) на страницу dashboard
            return redirect(url_for('main.dashboard'))

        else:
            flash('Неверное имя пользователя или пароль', 'danger')  # Если данные неверные, показываем сообщение

    return render_template('login.html', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        # Проверка на существующего пользователя с таким username
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user:
            flash('Пользователь с таким логином уже существует', 'danger')
            return render_template('register.html', form=form)

        # Проверка на существующего пользователя с таким email
        existing_email = User.query.filter_by(email=form.email.data).first()
        if existing_email:
            flash('Пользователь с таким email уже существует', 'danger')
            return render_template('register.html', form=form)

        # Дополнительная валидация для студентов
        if form.role.data == 'student' and not form.group_number.data:
            flash('Для студентов номер группы обязателен', 'danger')
            return render_template('register.html', form=form)

        hashed_password = generate_password_hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password=hashed_password,
            role=form.role.data,
            full_name=form.full_name.data,
            group_number=form.group_number.data if form.role.data == 'student' else None
        )

        try:
            db.session.add(user)
            db.session.commit()
            flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
            return redirect(url_for('auth.login'))
        except IntegrityError:
            db.session.rollback()
            flash('Произошла ошибка при регистрации. Возможно, пользователь с такими данными уже существует.', 'danger')

    return render_template('register.html', form=form)


@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))


