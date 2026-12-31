import os
import secrets

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or secrets.token_urlsafe(48)
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
ROOT_URLCONF = "backend.urls"
INSTALLED_APPS = ["backend"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.middleware.csrf.CsrfViewMiddleware"]
USE_TZ = True
TIME_ZONE = "UTC"
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "HOST": os.environ.get("PGHOST", "127.0.0.1"),
    "PORT": os.environ.get("PGPORT", "5432"),
    "NAME": os.environ.get("PGDATABASE", "darwin"),
    "USER": os.environ.get("PGUSER", ""),
    "PASSWORD": os.environ.get("PGPASSWORD", ""),
    "OPTIONS": {"connect_timeout": 5},
}}

ui = os.environ.get("DARWIN_UI_ORIGIN", "")
CSRF_TRUSTED_ORIGINS = [ui] if ui else []

# A public deployment must explicitly enable the private workspace.
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
PUBLIC = bool(RENDER_HOST or os.environ.get("RENDER"))
if PUBLIC:
    ALLOWED_HOSTS = [RENDER_HOST] if RENDER_HOST else []
    CSRF_TRUSTED_ORIGINS = ["https://" + RENDER_HOST] if RENDER_HOST else []
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    MIDDLEWARE.insert(1, "backend.access.WorkspaceGate")
if os.environ.get("DATABASE_URL"):
    import dj_database_url
    DATABASES["default"] = dj_database_url.config(conn_max_age=0)
    if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        raise RuntimeError("DARWIN requires a PostgreSQL database")
    DATABASES["default"].setdefault("OPTIONS", {})["connect_timeout"] = 5
