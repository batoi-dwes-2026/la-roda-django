import os
from pathlib import Path

from dotenv import load_dotenv

# Les opcions sensibles es lligen de l’entorn; .env aporta valors locals.
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.getenv("DJANGO_DEBUG", "false").lower() == "true"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "banc",
]
# S’executen en ordre en entrar i en ordre invers en tornar la resposta.
# La sessió ha d’estar disponible abans de seleccionar l’idioma.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "banc.middleware.SeleccionaIdioma",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
# Les plantilles reben les dades de render() i les variables dels context_processors.
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.template.context_processors.i18n",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
# Connexió MySQL compartida per l’ORM; TEST selecciona la base usada per les proves.
DATABASES = {"default": {
    "ENGINE": "django.db.backends.mysql",
    "HOST": os.getenv("DB_HOST", "mysql"),
    "PORT": os.getenv("DB_PORT", "3306"),
    "NAME": os.getenv("DB_NAME", "la_roda_django"),
    "USER": os.getenv("DB_USER", "roda"),
    "PASSWORD": os.environ["DB_PASSWORD"],
    "OPTIONS": {"charset": "utf8mb4", "init_command": "SET sql_mode='STRICT_TRANS_TABLES'"},
    "TEST": {"NAME": "testing"},
}}
# Indica a Django que use el membre propi del banc en lloc de l’usuari estàndard.
AUTH_USER_MODEL = "banc.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "cataleg"
LOGOUT_REDIRECT_URL = "cataleg"
# Idioma per defecte i idiomes permesos; les traduccions es busquen en locale/.
LANGUAGE_CODE = "ca"
LANGUAGES = [("ca", "Valencià"), ("es", "Castellano")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Europe/Madrid"
USE_I18N = True
USE_TZ = True
# Els estàtics són CSS i altres recursos; collectstatic els reunix en STATIC_ROOT.
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
# En desenvolupament, Mailpit rep els correus SMTP per poder inspeccionar-los.
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("MAIL_HOST", "mailpit")
EMAIL_PORT = int(os.getenv("MAIL_PORT", "1025"))
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = f"La Roda <{os.getenv('MAIL_FROM_ADDRESS', 'hello@example.test')}>"
# Les cookies segures exigixen HTTPS quan DEBUG està desactivat.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
