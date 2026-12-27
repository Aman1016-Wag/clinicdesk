"""
Production settings for ClinicDesk.

Production must never start with an empty SECRET_KEY.
"""

from django.core.exceptions import ImproperlyConfigured

from .base import *

# Production must provide SECRET_KEY explicitly.
# There is no fallback or default value.
SECRET_KEY = env("SECRET_KEY")

if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY must be configured before production can start.")


# -----------------------------------------------------
# PRODUCTION DEBUG
# -----------------------------------------------------

# Never enable Django debug mode in production.
DEBUG = False


# -----------------------------------------------------
# HTTPS AND SECURITY SETTINGS
# -----------------------------------------------------

SECURE_SSL_REDIRECT = True

SESSION_COOKIE_SECURE = True

CSRF_COOKIE_SECURE = True

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


# Start with one hour of HSTS.
# Increase this only after confirming HTTPS works correctly.
SECURE_HSTS_SECONDS = 3600

# Apply HTTPS requirements to all subdomains.
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Allow the domain to be considered for browser HSTS preload lists.
SECURE_HSTS_PRELOAD = True

# -----------------------------------------------------
# PRODUCTION JSON LOGGING
# -----------------------------------------------------

LOGGING["formatters"]["json"] = {
    "()": "config.middleware.JSONLogFormatter",
}

LOGGING["handlers"]["console"]["formatter"] = "json"
