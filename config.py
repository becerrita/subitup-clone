# ============================================================
# CONFIG FILE – App settings
# ============================================================
import os

class Config:
    # ---- SECURITY ----
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change-this-to-something-secret-123')

    # ---- DATABASE ----
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///subitup.db')

    # Railway gives PostgreSQL URLs starting with "postgres://"
    # but SQLAlchemy needs "postgresql://" — this fixes that:
    if DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---- APP INFO ----
    APP_NAME = "MIT Rec SubItUp Clone"
    SHIFTS_PER_PAGE = 20