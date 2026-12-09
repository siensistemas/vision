from pathlib import Path
from decouple import config as env, Csv

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = env("SECRET_KEY", default="django-insecure-visionmedical-cambiar-en-produccion")
DEBUG = env("DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = env("ALLOWED_HOSTS", default="*", cast=Csv())

# Prefijo de despliegue (subruta). Vacio en desarrollo; "/vision" en produccion.
SCRIPT_PREFIX = env("SCRIPT_PREFIX", default="").strip()
if SCRIPT_PREFIX and not SCRIPT_PREFIX.startswith("/"):
    SCRIPT_PREFIX = "/" + SCRIPT_PREFIX
SCRIPT_PREFIX = SCRIPT_PREFIX.rstrip("/")
FORCE_SCRIPT_NAME = SCRIPT_PREFIX or None

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "apps.core.apps.CoreConfig",
    "apps.pacientes.apps.PacientesConfig",
    "apps.ventas.apps.VentasConfig",
    "apps.laboratorio.apps.LaboratorioConfig",
    "apps.devoluciones.apps.DevolucionesConfig",
    "apps.reportes.apps.ReportesConfig",
    "apps.brigadas.apps.BrigadasConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.global_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

_db_engine = env("DATABASE_ENGINE", default="django.db.backends.sqlite3")

if _db_engine == "django.db.backends.postgresql":
    DATABASES = {
        "default": {
            "ENGINE": _db_engine,
            "NAME": env("DATABASE_NAME", default="dbvision"),
            "USER": env("DATABASE_USER", default="vision_user"),
            "PASSWORD": env("DATABASE_PASSWORD", default=""),
            "HOST": env("DATABASE_HOST", default="127.0.0.1"),
            "PORT": env("DATABASE_PORT", default="5432"),
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

STATIC_URL = f"{SCRIPT_PREFIX}/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = f"{SCRIPT_PREFIX}/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "core:login"
LOGIN_REDIRECT_URL = "core:dashboard"
LOGOUT_REDIRECT_URL = "core:login"

SESSION_COOKIE_AGE = 60 * 60 * 8

# Produccion detras de Cloudflare + nginx
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SESSION_COOKIE_SECURE = env("SESSION_COOKIE_SECURE", default=False, cast=bool)
CSRF_COOKIE_SECURE = env("CSRF_COOKIE_SECURE", default=False, cast=bool)

# Cookies propias para no chocar con las otras apps Django del mismo dominio.
SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", default="vision_sessionid")
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", default="vision_csrftoken")
SESSION_COOKIE_PATH = SCRIPT_PREFIX or "/"
CSRF_COOKIE_PATH = SCRIPT_PREFIX or "/"
