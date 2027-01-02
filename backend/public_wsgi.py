"""Django entry point for the Vercel project. Never load the private workspace."""
import os
from django.core.wsgi import get_wsgi_application

os.environ["DJANGO_SETTINGS_MODULE"] = "backend.public_settings"
application = get_wsgi_application()
