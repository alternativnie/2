from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    full_name = db.Column(db.String(150), nullable=True)
    group_number = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    topics_created = db.relationship('Topic', backref='teacher', lazy=True)
    assigned_topics = db.relationship('StudentTopic', back_populates='student', lazy=True)

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_teacher_or_admin(self):
        return self.role in ['teacher', 'admin']

class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    # Relationships

    student_assignments = db.relationship('StudentTopic', back_populates='topic', lazy=True)


class StudentTopic(db.Model):
    __tablename__ = 'student_topics'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey('topic.id'), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    comment = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='in_progress')
    teacher_comment = db.Column(db.Text, nullable=True)
    __table_args__ = (
        db.UniqueConstraint('student_id', name='unique_student_assignment'),
    )

    student = db.relationship('User', back_populates='assigned_topics')
    topic = db.relationship('Topic', back_populates='student_assignments')

    def has_comment(self):
        """Проверяет, есть ли комментарий"""
        return self.comment is not None and len(self.comment.strip()) > 0


class SupervisorChangeRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    current_teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    new_teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    status = db.Column(db.String(20))  # 'pending', 'approved', 'rejected'
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship('User', foreign_keys=[student_id])
    current_teacher = db.relationship('User', foreign_keys=[current_teacher_id])
    new_teacher = db.relationship('User', foreign_keys=[new_teacher_id])
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))