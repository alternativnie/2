from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Optional
from app.models import User

class LoginForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Войти')

class RegistrationForm(FlaskForm):
    full_name = StringField('ФИО', validators=[DataRequired()])
    username = StringField('Логин', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[
        DataRequired(),
        Email(message='Введите корректный email-адрес')
    ])
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Подтвердите пароль',
                                  validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Роль', choices=[
        ('student', 'Студент'),
        ('teacher', 'Преподаватель'),
        ('admin', 'Администратор')
    ], validators=[DataRequired()])
    group_number = StringField('Номер группы')
    submit = SubmitField('Зарегистрироваться')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Этот email уже используется')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Это имя пользователя уже занято. Выберите другое.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Этот email уже используется.')

class CreateTopicForm(FlaskForm):
    title = StringField('Название темы', validators=[
        DataRequired(),
        Length(max=200, message='Название темы не должно превышать 200 символов')
    ])
    description = TextAreaField('Описание', validators=[Optional()])
    submit = SubmitField('Создать тему')

class AssignTopicForm(FlaskForm):
    username = StringField('Логин студента', validators=[DataRequired()])
    submit = SubmitField('Назначить тему')

class EditProfileForm(FlaskForm):
    full_name = StringField('ФИО', validators=[DataRequired()])
    email = StringField('Email', validators=[
        DataRequired(),
        Email(message='Введите корректный email-адрес')
    ])
    current_password = PasswordField('Текущий пароль', validators=[Optional()])
    new_password = PasswordField('Новый пароль', validators=[Optional(), Length(min=6)])
    confirm_password = PasswordField('Подтвердите новый пароль',
                                  validators=[EqualTo('new_password', message='Пароли должны совпадать')])
    group_number = StringField('Номер группы', validators=[Optional()])
    submit = SubmitField('Сохранить изменения')

    def __init__(self, original_email, user_role, *args, **kwargs):
        super(EditProfileForm, self).__init__(*args, **kwargs)
        self.original_email = original_email
        self.user_role = user_role

    def validate_email(self, email):
        if email.data != self.original_email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Этот email уже используется. Выберите другой.')

    def validate_group_number(self, group_number):
        # Для студентов группа обязательна, для других ролей - нет
        if self.user_role == 'student' and not group_number.data:
            raise ValidationError('Для студентов номер группы обязателен.')
