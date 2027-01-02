"""Only the two public, stateless endpoints run on Vercel."""
import os
import secrets

SECRET_KEY = secrets.token_urlsafe(48)
DEBUG = False
ROOT_URLCONF = "backend.public_urls"
WSGI_APPLICATION = "backend.public_wsgi.application"
ALLOWED_HOSTS = [host for host in (
    os.getenv("VERCEL_PROJECT_PRODUCTION_URL"), os.getenv("VERCEL_URL"),
    os.getenv("VERCEL_BRANCH_URL"), os.getenv("DARWIN_API_HOST"),
) if host and "*" not in host and "/" not in host and not host.startswith(".")]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware"]
DATA_UPLOAD_MAX_MEMORY_SIZE = 512
USE_TZ = True
