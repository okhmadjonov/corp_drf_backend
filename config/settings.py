import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from corsheaders.defaults import default_headers
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_str(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None:
        raise ImproperlyConfigured(f"{name} .env faylida ko'rsatilmagan")
    return value


def env_int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def env_list(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name)
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


SECRET_KEY = env_str("SECRET_KEY")
DEBUG = env_bool("DEBUG")
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", ["localhost", "127.0.0.1"])


INSTALLED_APPS = [
    # birinchi turishi shart: uning `runserver` buyrug'i (odatiy port 8001)
    # staticfiles'nikidan ustun bo'lishi uchun
    "apps.core",

    # Django admin/sessions kerak emas: o'z admin panelimiz (corp_admin) bor
    "django.contrib.auth",          # parol hash, AbstractBaseUser uchun
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",

    "rest_framework",
    "corsheaders",
    "drf_spectacular",

    # o'z ilovalarimiz (modeli borlari; catalog/uploads/users faqat view'lar)
    "apps.accounts",
    "apps.categories",
    "apps.clothes",
    "apps.patterns",
    "apps.favorites",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",   # eng tepada bo'lishi shart
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    },
]


# --- Baza ---
DATABASES = {"default": dj_database_url.parse(
    env_str("DATABASE_URL"), conn_max_age=60)}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

# Django'ning login backend'ini ishlatmaymiz (o'z JWT'imiz bor).
# login esa faqat tiriklar orasida unique (partial) -> W004 ogohlantirishi o'chiriladi.
AUTHENTICATION_BACKENDS = []
SILENCED_SYSTEM_CHECKS = ["auth.W004"]

# --- Til / vaqt ---
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = False
USE_TZ = True


# --- URL ---
# FastAPI yo'llari "/" bilan tugamaydi (/auth/login, /admin/clothes) -> bir xil qoldiramiz
APPEND_SLASH = False


# --- Static / media ---
STATIC_URL = "static/"
UPLOAD_DIR = BASE_DIR / env_str("UPLOAD_DIR", "uploads")
MEDIA_ROOT = UPLOAD_DIR / "public"      # rasmlar: ochiq, /media orqali
# PDF: yopiq, faqat admin endpoint orqali
PRIVATE_ROOT = UPLOAD_DIR / "private"
MEDIA_URL = "/media/"

MAX_IMAGE_MB = env_int("MAX_IMAGE_MB", 5)
MAX_PDF_MB = env_int("MAX_PDF_MB", 20)
DATA_UPLOAD_MAX_MEMORY_SIZE = (MAX_PDF_MB + 1) * 1024 * 1024


# --- CORS ---
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ORIGINS",
    [
        # sayt: 8000, admin: 5000 (backend o'zi 8001 da)
        "http://localhost:8000", "http://localhost:5000",
        "http://127.0.0.1:8000", "http://127.0.0.1:5000",
    ],
)
CORS_ALLOW_CREDENTIALS = True                       # refresh cookie uchun
CORS_ALLOW_HEADERS = (*default_headers, "x-app")    # X-App: admin | site


# --- DRF ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "apps.core.exceptions.exception_handler",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Corp Backend (DRF)",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,     # /openapi.json ning o'zi ro'yxatda ko'rinmasin
    "COMPONENT_SPLIT_REQUEST": True,   # so'rov va javob sxemalari alohida
}


# --- JWT / auth (o'zimizniki) ---
JWT_ALGORITHM = env_str("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_LIFETIME = timedelta(
    minutes=env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 15))
REFRESH_TOKEN_LIFETIME = timedelta(
    days=env_int("REFRESH_TOKEN_EXPIRE_DAYS", 7))
REFRESH_GRACE_SECONDS = 30

COOKIE_SECURE = env_bool("COOKIE_SECURE")
COOKIE_SAMESITE = env_str("COOKIE_SAMESITE", "Lax")

SUPERADMIN_LOGIN = env_str("SUPERADMIN_LOGIN")
SUPERADMIN_PASSWORD = env_str("SUPERADMIN_PASSWORD")
SUPERADMIN_FULL_NAME = env_str("SUPERADMIN_FULL_NAME", "Super Admin")
