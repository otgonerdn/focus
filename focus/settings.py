"""Focus marketplace settings. Local development defaults; override with environment variables in production."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Production must set DJANGO_SECRET_KEY; the fallback only exists so `runserver` works out of the box.
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'dev-only-insecure-key-change-me')
DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'
ALLOWED_HOSTS = [h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',') if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get('DJANGO_CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()]

if not DEBUG and SECRET_KEY == 'dev-only-insecure-key-change-me':
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('Set DJANGO_SECRET_KEY when DJANGO_DEBUG=0.')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'market',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

if not DEBUG:
    # serves the collected static files from the app itself, so production needs no separate web server
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

ROOT_URLCONF = 'focus.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'market.context_processors.shop',
            ],
        },
    },
]

WSGI_APPLICATION = 'focus.wsgi.application'

# One SQLite file is enough for a small shop and costs nothing to run; the path is configurable so a container can keep it on a volume.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.environ.get('DJANGO_DB_PATH') or BASE_DIR / 'db.sqlite3',
        'OPTIONS': {'timeout': 20},
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 6}},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'mn'
TIME_ZONE = 'Asia/Ulaanbaatar'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = Path(os.environ.get('DJANGO_STATIC_ROOT') or BASE_DIR / 'staticfiles')
MEDIA_URL = 'media/'
MEDIA_ROOT = Path(os.environ.get('DJANGO_MEDIA_ROOT') or BASE_DIR / 'media')
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},   # gzip/brotli, no manifest to build
}
SERVE_MEDIA = os.environ.get('DJANGO_SERVE_MEDIA', '0') == '1'   # 1: let Django serve /media (when no proxy does)
BACKUP_DIR = Path(os.environ.get('DJANGO_BACKUP_DIR') or BASE_DIR / 'backups')
BACKUP_KEEP = int(os.environ.get('DJANGO_BACKUP_KEEP', '14'))   # newest N database backups are kept

# Features that are not in the use case diagram (chat orders, finance, work plan, settlements view, trust score, forecasts, receipts,
# favourites). They are built and tested but hidden unless FOCUS_EXTRAS=1, so the shop shows exactly what the diagram describes.
FOCUS_EXTRAS = os.environ.get('FOCUS_EXTRAS', '0') == '1'
TEST_RUNNER = 'focus.testing.ExtrasRunner'

# Payments. The demo gateway is for trying the shop out; turn it off in production.
DEMO_PAYMENTS = os.environ.get('DJANGO_DEMO_PAYMENTS', '1' if DEBUG else '0') == '1'
COD_MAX_AMOUNT = int(os.environ.get('COD_MAX_AMOUNT', '500000'))          # cash on delivery is refused above this total (₮)
TRANSFER_HOLD_HOURS = int(os.environ.get('TRANSFER_HOLD_HOURS', '24'))    # an unpaid bank-transfer order is released after this

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'market:login'
LOGIN_REDIRECT_URL = 'market:home'
LOGOUT_REDIRECT_URL = 'market:home'

SESSION_COOKIE_AGE = 60 * 60 * 24 * 30
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False

if os.environ.get('DJANGO_BEHIND_PROXY') == '1':
    # TLS ends at the reverse proxy (Caddy); trust its header so Django knows the request was https
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    USE_X_FORWARDED_HOST = True

if not DEBUG:
    SECURE_SSL_REDIRECT = os.environ.get('DJANGO_SSL_REDIRECT', '1') == '1'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600

LOG_DIR = BASE_DIR / 'logs'
if not DEBUG:
    LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {'default': {'format': '{asctime} {levelname} {name}: {message}', 'style': '{'}},
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'default'},
        **({} if DEBUG else {
            'file': {
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': LOG_DIR / 'focus.log',
                'maxBytes': 5 * 1024 * 1024,
                'backupCount': 3,
                'formatter': 'default',
            },
        }),
    },
    'root': {
        'handlers': ['console'] if DEBUG else ['console', 'file'],
        'level': os.environ.get('DJANGO_LOG_LEVEL', 'WARNING'),
    },
}
