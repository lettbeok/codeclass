import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent      # папка backend
PROJECT_DIR = BASE_DIR.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"
# Здесь лежат база данных, резервные копии и журнал ошибок. Для разработки укажите другую папку,
# чтобы не трогать настоящие данные: set CODECLASS_DATA_DIR=C:\codeclass-dev
DATA_DIR = Path(os.environ.get("CODECLASS_DATA_DIR") or PROJECT_DIR / "data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

_key_file = DATA_DIR / "secret.txt"
if not _key_file.exists():
    _key_file.write_text(get_random_secret_key(), encoding="utf-8")
SECRET_KEY = _key_file.read_text(encoding="utf-8").strip()

DEBUG = os.environ.get("CODECLASS_DEBUG") == "1"   # только для разработки
ALLOWED_HOSTS = ["*"]                 # сайт работает только в школьной сети

# Приложение использует только те, что стоят в списке раньше него: проверяет core/tests/test_structure.py.
LOCAL_APPS = ["core", "people", "courses", "activity", "works"]
INSTALLED_APPS = [
    "config.apps.AdminConfig",         # /admin/, см. config/admin.py
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",   # иначе runserver отдаёт Pyodide без CORS и Python в браузере не загружается
    "django.contrib.staticfiles",
    "school",      # только история миграций: до разделения всё лежало здесь
    *LOCAL_APPS,
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{      # нужны только админке, остальные страницы рисует фронтенд
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": DATA_DIR / "db.sqlite3",
    "OPTIONS": {
        "timeout": 20,
        "transaction_mode": "IMMEDIATE",
        "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
    },
}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]
CSRF_FAILURE_VIEW = "core.views.errors.csrf_failure"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True   # компьютеры в классе общие
SECURE_CROSS_ORIGIN_OPENER_POLICY = None

LANGUAGE_CODE = "ru"
TIME_ZONE = "Asia/Qyzylorda"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [("vendor", FRONTEND_DIR / "vendor")]
if (FRONTEND_DIR / "dist").exists():      # появляется после npm run build
    STATICFILES_DIRS.append(FRONTEND_DIR / "dist")
WHITENOISE_USE_FINDERS = True
WHITENOISE_MAX_AGE = 0
# На Windows тип файлов берётся из реестра и бывает неверным, поэтому задаём явно.
WHITENOISE_MIMETYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm"}


def _cache_static(headers, path, url):
    if "/vendor/pyodide/" in url:
        headers["Cache-Control"] = "public, max-age=2592000"
    elif "/static/assets/" in url:        # в имени файла есть хеш содержимого
        headers["Cache-Control"] = "public, max-age=31536000, immutable"


WHITENOISE_ADD_HEADERS_FUNCTION = _cache_static

# Без этого при DEBUG = False ошибки сервера нигде не видны.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"errors": {
        "class": "logging.handlers.RotatingFileHandler", "filename": DATA_DIR / "errors.log",
        "level": "ERROR", "formatter": "plain", "encoding": "utf-8", "delay": True,
        "maxBytes": 1_000_000, "backupCount": 3,
    }},
    "loggers": {"django": {"handlers": ["errors"]}},
}
