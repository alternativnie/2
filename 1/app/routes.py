from flask import Blueprint, render_template, redirect, url_for, flash, abort, request, make_response, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import User, Topic, StudentTopic
from app.forms import CreateTopicForm, AssignTopicForm, EditProfileForm
from werkzeug.security import check_password_hash, generate_password_hash
from openpyxl import Workbook
from io import BytesIO
import os

main_bp = Blueprint('main', __name__)


# Вспомогательная функция для проверки прав доступа
def can_edit_topic(topic):
    """Проверяет, может ли текущий пользователь редактировать тему"""
    if current_user.role == 'admin':
        return True
    elif current_user.role == 'teacher' and topic.teacher_id == current_user.id:
        return True
    return False


@main_bp.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')


@main_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'teacher':
        topics = Topic.query.filter_by(teacher_id=current_user.id).all()
        return render_template('dashboard.html',
                               topics=topics,
                               is_admin=False)

    elif current_user.role == 'admin':
        topics = Topic.query.options(
            db.joinedload(Topic.student_assignments).joinedload(StudentTopic.student)
        ).all()
        return render_template('dashboard.html',
                               topics=topics,
                               is_admin=True)

    else:
        student_topics = StudentTopic.query.filter_by(student_id=current_user.id).all()
        topics = [st.topic for st in student_topics]
        return render_template('student/topics.html', topics=topics)


@main_bp.route('/create_topic', methods=['GET', 'POST'])
@login_required
def create_topic():
    """Создание новой темы (только для учителей)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    form = CreateTopicForm()

    if form.validate_on_submit():
        topic = Topic(
            title=form.title.data,
            description=form.description.data,
            teacher_id=current_user.id
        )
        db.session.add(topic)
        db.session.commit()
        flash('Тема успешно создана', 'success')
        return redirect(url_for('main.dashboard'))

    return render_template('teacher/create_topic.html', form=form)


@main_bp.route('/assign_topic/<int:topic_id>', methods=['GET', 'POST'])
@login_required
def assign_topic(topic_id):
    """Назначение темы студенту (только для учителей)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    topic = Topic.query.get_or_404(topic_id)

    # Используем нашу функцию проверки прав
    if not can_edit_topic(topic):
        abort(403)

    form = AssignTopicForm()

    if form.validate_on_submit():
        student = User.query.filter_by(username=form.username.data, role='student').first()

        if not student:
            flash('Студент не найден', 'danger')
        else:
            existing_assignment = StudentTopic.query.filter_by(student_id=student.id).first()

            if existing_assignment:
                flash(f'У студента {student.full_name} уже есть тема: {existing_assignment.topic.title}', 'warning')
            else:
                try:
                    assignment = StudentTopic(
                        student_id=student.id,
                        topic_id=topic.id
                    )
                    db.session.add(assignment)
                    db.session.commit()
                    flash(f'Тема успешно назначена студенту: {student.full_name}', 'success')
                    return redirect(url_for('main.dashboard'))
                except IntegrityError:
                    db.session.rollback()
                    flash('Ошибка: у студента уже есть тема', 'danger')

    return render_template('teacher/assign_topic.html', topic=topic, form=form)


@main_bp.route('/delete_topic/<int:topic_id>', methods=['POST'])
@login_required
def delete_topic(topic_id):
    """Удаление темы (только для учителей и администраторов)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    topic = Topic.query.get_or_404(topic_id)

    # Используем нашу функцию проверки прав
    if not can_edit_topic(topic):
        abort(403)

    try:
        # Получаем имена студентов для сообщения
        students = [st.student.full_name for st in topic.student_assignments]

        # Удаляем все связи студентов с этой темой
        StudentTopic.query.filter_by(topic_id=topic.id).delete()
        db.session.delete(topic)
        db.session.commit()

        if students:
            flash(f'Тема удалена. Отменены назначения для: {", ".join(students)}', 'success')
        else:
            flash('Тема успешно удалена', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении темы: {str(e)}', 'danger')

    return redirect(url_for('main.dashboard'))


@main_bp.route('/unassign_topic/<int:assignment_id>', methods=['POST'])
@login_required
def unassign_topic(assignment_id):
    """Отмена назначения темы (только для учителей и администраторов)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    assignment = StudentTopic.query.get_or_404(assignment_id)

    # Используем нашу функцию проверки прав
    if not can_edit_topic(assignment.topic):
        abort(403)

    student_name = assignment.student.full_name
    topic_title = assignment.topic.title

    try:
        db.session.delete(assignment)
        db.session.commit()
        flash(f'Тема "{topic_title}" отменена для студента {student_name}', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect(url_for('main.dashboard'))


@main_bp.route('/students')
@login_required
def students_list():
    """Список студентов с поиском и фильтрацией (только для учителей)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    # Параметры поиска
    search_query = request.args.get('search', '')
    group_filter = request.args.get('group', '')

    query = User.query.filter_by(role='student')

    if search_query:
        query = query.filter(or_(
            User.full_name.ilike(f'%{search_query}%'),
            User.username.ilike(f'%{search_query}%'),
            User.group_number.ilike(f'%{search_query}%')
        ))

    if group_filter:
        query = query.filter_by(group_number=group_filter)

    students = query.order_by(User.full_name).all()

    # Получаем список всех групп для фильтра
    groups = db.session.query(User.group_number) \
        .filter(User.group_number.isnot(None)) \
        .distinct().all()

    return render_template('teacher/students.html',
                           students=students,
                           groups=groups,
                           search_query=search_query,
                           group_filter=group_filter)


@main_bp.route('/student/<int:student_id>')
@login_required
def student_detail(student_id):
    """Детальная информация о студенте (только для учителей)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    student = User.query.get_or_404(student_id)
    if student.role != 'student':
        abort(404)

    assignment = StudentTopic.query.filter_by(student_id=student.id).first()

    return render_template('teacher/student_detail.html',
                           student=student,
                           assignment=assignment)


@main_bp.route('/update_comment/<int:assignment_id>', methods=['POST'])
@login_required
def update_comment(assignment_id):
    """Обновление комментария к работе студента (только для учителей)"""
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    assignment = StudentTopic.query.get_or_404(assignment_id)

    # Используем нашу функцию проверки прав
    if not can_edit_topic(assignment.topic):
        abort(403)

    comment = request.form.get('comment', '').strip()
    assignment.comment = comment if comment else None
    db.session.commit()

    flash('Комментарий сохранен', 'success')
    return redirect(url_for('main.student_detail', student_id=assignment.student_id))


@main_bp.route('/export_students')
@login_required
def export_students():
    if current_user.role not in ['teacher', 'admin']:
        abort(403)

    # Получаем всех студентов с их темами
    students = User.query.filter_by(role='student').options(
        db.joinedload(User.assigned_topics).joinedload(StudentTopic.topic)
    ).order_by(User.group_number, User.full_name).all()

    # Создаем Excel файл
    wb = Workbook()
    ws = wb.active
    ws.title = "Студенты"

    # Заголовки
    headers = [
        'ФИО', 'Группа', 'Логин', 'Email',
        'Тема', 'Комментарий', 'Дата назначения'
    ]
    ws.append(headers)

    # Данные
    for student in students:
        assignment = student.assigned_topics[0] if student.assigned_topics else None
        row = [
            student.full_name,
            student.group_number,
            student.username,
            student.email,
            assignment.topic.title if assignment else '',
            assignment.comment if assignment and assignment.comment else '',
            assignment.assigned_at.strftime('%d.%m.%Y') if assignment else ''
        ]
        ws.append(row)

    # Сохраняем в буфер
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    # Создаем ответ
    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = 'attachment; filename=students_export.xlsx'

    return response


@main_bp.route('/admin')
@login_required
def admin_panel():
    if current_user.role != 'admin':
        abort(403)

    teachers = User.query.filter_by(role='teacher').all()
    students = User.query.filter_by(role='student').all()

    return render_template('admin/panel.html',
                           teachers=teachers,
                           students=students)


@main_bp.route('/assign_teacher/<int:student_id>', methods=['POST'])
@login_required
def assign_teacher(student_id):
    if not current_user.is_admin:
        abort(403)

    student = User.query.get_or_404(student_id)
    teacher_id = request.form.get('teacher_id')

    # Находим выбранного преподавателя
    teacher = User.query.get(teacher_id)
    if not teacher:
        flash('Преподаватель не найден', 'danger')
        return redirect(url_for('main.manage_teachers'))

    # Удаляем текущее назначение (если есть)
    StudentTopic.query.filter_by(student_id=student.id).delete()

    # Создаем новую тему ОТ ИМЕНИ ВЫБРАННОГО ПРЕПОДАВАТЕЛЯ
    topic = Topic(
        title="Индивидуальное руководство",
        teacher_id=teacher_id,  # Важно: teacher_id, а не current_user.id
        description=f"Индивидуальная тема для {student.full_name}"
    )
    db.session.add(topic)
    db.session.flush()

    # Создаем назначение
    assignment = StudentTopic(
        student_id=student.id,
        topic_id=topic.id
    )
    db.session.add(assignment)

    try:
        db.session.commit()
        flash(f'Для {student.full_name} назначен преподаватель {teacher.full_name}', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при назначении преподавателя: {str(e)}', 'danger')

    return redirect(url_for('main.manage_teachers'))


@main_bp.route('/manage_teachers')
@login_required
def manage_teachers():
    if not current_user.is_admin:
        abort(403)

    students = User.query.filter_by(role='student').options(
        db.joinedload(User.assigned_topics).joinedload(StudentTopic.topic).joinedload(Topic.teacher)
    ).order_by(User.group_number, User.full_name).all()

    return render_template('admin/manage_teachers.html', students=students)


@main_bp.route('/admin_assign_teacher/<int:student_id>', methods=['GET', 'POST'])
@login_required
def admin_assign_teacher(student_id):
    if not current_user.is_admin:
        abort(403)

    student = User.query.get_or_404(student_id)
    teachers = User.query.filter_by(role='teacher').all()

    if request.method == 'POST':
        teacher_id = request.form.get('teacher_id')

        teacher = User.query.get(teacher_id)
        if not teacher:
            flash('Преподаватель не найден', 'danger')
            return render_template('admin/assign_teacher.html',
                                   student=student,
                                   teachers=teachers)

        # Находим текущее назначение студента
        current_assignment = StudentTopic.query.filter_by(student_id=student.id).first()

        if current_assignment:
            # ПЕРЕДАЕМ СУЩЕСТВУЮЩУЮ ТЕМУ НОВОМУ ПРЕПОДАВАТЕЛЮ
            current_assignment.topic.teacher_id = teacher_id
            flash(f'Тема "{current_assignment.topic.title}" передана преподавателю {teacher.full_name}', 'success')
        else:
            # Если у студента нет темы, создаем новую
            topic = Topic(
                title=f"Тема для {student.full_name}",
                teacher_id=teacher_id,
                description=f"Индивидуальная тема для студента {student.full_name}"
            )
            db.session.add(topic)
            db.session.flush()

            assignment = StudentTopic(
                student_id=student.id,
                topic_id=topic.id
            )
            db.session.add(assignment)
            flash(f'Для {student.full_name} создана новая тема и назначен преподаватель {teacher.full_name}', 'success')

        try:
            db.session.commit()
            return redirect(url_for('main.manage_teachers'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при назначении преподавателя: {str(e)}', 'danger')

    return render_template('admin/assign_teacher.html',
                           student=student,
                           teachers=teachers)


@main_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Редактирование профиля пользователя"""
    form = EditProfileForm(
        original_email=current_user.email,
        user_role=current_user.role
    )

    # Заполняем форму текущими данными
    if request.method == 'GET':
        form.full_name.data = current_user.full_name
        form.email.data = current_user.email
        form.group_number.data = current_user.group_number

    if form.validate_on_submit():
        # Проверяем, изменился ли email
        if form.email.data != current_user.email:
            existing_email = User.query.filter_by(email=form.email.data).first()
            if existing_email:
                flash('Этот email уже используется. Выберите другой.', 'danger')
                return render_template('auth/profile.html', form=form)

        # Проверяем пароль, если меняем его
        if form.new_password.data:
            if not form.current_password.data:
                flash('Для смены пароля необходимо ввести текущий пароль', 'danger')
                return render_template('auth/profile.html', form=form)

            if not check_password_hash(current_user.password, form.current_password.data):
                flash('Неверный текущий пароль', 'danger')
                return render_template('auth/profile.html', form=form)

        # Обновляем данные пользователя
        current_user.full_name = form.full_name.data
        current_user.email = form.email.data

        # Обновляем пароль, если указан новый
        if form.new_password.data:
            current_user.password = generate_password_hash(form.new_password.data)

        # Обновляем группу (для студентов обязательно, для других - очищаем)
        if current_user.role == 'student':
            if not form.group_number.data:
                flash('Для студентов номер группы обязателен', 'danger')
                return render_template('auth/profile.html', form=form)
            current_user.group_number = form.group_number.data
        else:
            # Для не-студентов очищаем группу
            current_user.group_number = None

        try:
            db.session.commit()
            flash('Профиль успешно обновлен', 'success')
            return redirect(url_for('main.profile'))
        except IntegrityError:
            db.session.rollback()
            flash('Произошла ошибка при обновлении профиля', 'danger')

    return render_template('auth/profile.html', form=form)


@main_bp.route('/update_group', methods=['POST'])
@login_required
def update_group():
    """Быстрое изменение группы (только для студентов)"""
    if current_user.role != 'student':
        abort(403)

    new_group = request.form.get('new_group', '').strip()

    if not new_group:
        flash('Номер группы не может быть пустым', 'danger')
        return redirect(url_for('main.profile'))

    current_user.group_number = new_group

    try:
        db.session.commit()
        flash('Номер группы успешно изменен', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Ошибка при изменении группы', 'danger')

    return redirect(url_for('main.profile'))