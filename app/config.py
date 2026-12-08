import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def database_uri():
    url = os.getenv('DATABASE_URL', '').strip()
    if not url:
        return f"sqlite:///{BASE_DIR / 'mekwok.db'}"
    if url.startswith('postgres://'):
        url = url.replace('postgres://', 'postgresql+psycopg://', 1)
    elif url.startswith('postgresql://'):
        url = url.replace('postgresql://', 'postgresql+psycopg://', 1)
    return url


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'change-me-in-production')
    EMAIL_PROVIDER = os.getenv('EMAIL_PROVIDER', 'smtp').strip().lower()
    RESEND_API_KEY = os.getenv('RESEND_API_KEY', '')
    GMAIL_CLIENT_ID = os.getenv('GMAIL_CLIENT_ID', '')
    GMAIL_CLIENT_SECRET = os.getenv('GMAIL_CLIENT_SECRET', '')
    GMAIL_REFRESH_TOKEN = os.getenv('GMAIL_REFRESH_TOKEN', '')
    MAIL_SERVER = os.getenv('MAIL_SERVER', '')
    MAIL_PORT = int(os.getenv('MAIL_PORT', '587'))
    MAIL_USERNAME = os.getenv('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', '')
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', '1').strip().lower() in {'1', 'true', 'yes', 'on'}
    MAIL_USE_SSL = os.getenv('MAIL_USE_SSL', '0').strip().lower() in {'1', 'true', 'yes', 'on'}
    PUBLIC_BASE_URL = os.getenv('PUBLIC_BASE_URL', '').rstrip('/')
    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 280,
    }
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_UPLOAD_MB', '5')) * 1024 * 1024
    WTF_CSRF_TIME_LIMIT = 3600
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', '0') == '1'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    PREFERRED_URL_SCHEME = 'https'
    TRUSTED_HOSTS = [h.strip() for h in os.getenv('TRUSTED_HOSTS', '').split(',') if h.strip()] or None
    RATELIMIT_DEFAULT = '200 per day;50 per hour'
    RATELIMIT_STORAGE_URI = (
        os.getenv('RATELIMIT_STORAGE_URI')
        or os.getenv('REDIS_URL')
        or 'memory://'
    )
    APP_NAME = 'MekWOK'
    CONTACT_EMAIL = os.getenv('CONTACT_EMAIL', 'hello@mekwok.cm')
    UPLOAD_FOLDER = str(BASE_DIR / 'instance' / 'uploads')
    OBJECT_STORAGE_BUCKET = os.getenv('OBJECT_STORAGE_BUCKET', '')
    OBJECT_STORAGE_ENDPOINT_URL = os.getenv('OBJECT_STORAGE_ENDPOINT_URL', '')
    OBJECT_STORAGE_REGION = os.getenv('OBJECT_STORAGE_REGION', 'auto')
    OBJECT_STORAGE_PREFIX = os.getenv('OBJECT_STORAGE_PREFIX', 'mekwok')
    SENTRY_DSN = os.getenv('SENTRY_DSN', '')
    SENTRY_TRACES_SAMPLE_RATE = float(os.getenv('SENTRY_TRACES_SAMPLE_RATE', '0'))
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
