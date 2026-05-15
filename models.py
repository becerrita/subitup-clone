# ============================================================
# DATABASE MODELS – Defines all tables
# ============================================================
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


# ============================================================
# TABLE 1: USERS
# ============================================================
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20),  default='staff')
    position      = db.Column(db.String(80))
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)


# ============================================================
# TABLE 2: SHIFTS
# ============================================================
class Shift(db.Model):
    __tablename__ = 'shifts'

    id               = db.Column(db.Integer, primary_key=True)
    title            = db.Column(db.String(120), nullable=False)
    location         = db.Column(db.String(120))
    notes            = db.Column(db.Text)
    start_time       = db.Column(db.DateTime, nullable=False)
    end_time         = db.Column(db.DateTime, nullable=False)
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    status           = db.Column(db.String(20), default='scheduled')
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    assigned_user = db.relationship('User', backref='shifts')


# ============================================================
# TABLE 3: SUB REQUESTS
# ============================================================
class SubRequest(db.Model):
    __tablename__ = 'sub_requests'

    id               = db.Column(db.Integer, primary_key=True)
    shift_id         = db.Column(db.Integer, db.ForeignKey('shifts.id'), nullable=False)
    requester_id     = db.Column(db.Integer, db.ForeignKey('users.id'),  nullable=False)
    covering_user_id = db.Column(db.Integer, db.ForeignKey('users.id'),  nullable=True)
    request_type     = db.Column(db.String(20))
    status           = db.Column(db.String(20), default='pending')
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    shift         = db.relationship('Shift')
    requester     = db.relationship('User', foreign_keys=[requester_id])
    covering_user = db.relationship('User', foreign_keys=[covering_user_id])


# ============================================================
# TABLE 4: AVAILABILITY
# ============================================================
class Availability(db.Model):
    __tablename__ = 'availability'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    day_of_week = db.Column(db.Integer)
    start_time  = db.Column(db.Time)
    end_time    = db.Column(db.Time)


# ============================================================
# TABLE 5: TIME-OFF REQUESTS
# ============================================================
class TimeOffRequest(db.Model):
    __tablename__ = 'time_off_requests'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date   = db.Column(db.Date, nullable=False)
    reason     = db.Column(db.Text)
    status     = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ============================================================
# TABLE 6: TASKS (NEW!)
# ------------------------------------------------------------
# 📌 Tasks attached to shifts (e.g., "Restock towels")
# ============================================================
class Task(db.Model):
    __tablename__ = 'tasks'

    id          = db.Column(db.Integer, primary_key=True)
    shift_id    = db.Column(db.Integer, db.ForeignKey('shifts.id'), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    completed   = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    shift = db.relationship('Shift', backref='tasks')