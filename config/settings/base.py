"""
Shared Django settings for ClinicDesk.

Development and production settings inherit from this file.
"""

import os
from pathlib import Path

import environ

# -----------------------------------------------------
# BASE DIRECTORY
# -----------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent.parent


# -----------------------------------------------------
# ENVIRONMENT VARIABLES
# -----------------------------------------------------

env = environ.Env(
    DEBUG=(bool, False),
)

if os.environ.get("DJANGO_SETTINGS_MODULE") in (
    "config.settings.dev",
    "config.settings.test",
):
    env.read_env(BASE_DIR / ".env")


# -----------------------------------------------------
# SECURITY AND ENVIRONMENT CONFIGURATION
# -----------------------------------------------------

# An empty default allows prod.py to explicitly reject
# a missing SECRET_KEY.
SECRET_KEY = env("SECRET_KEY", default="")

DEBUG = env("DEBUG")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])

CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=[],
)


# -----------------------------------------------------
# APPLICATIONS
# -----------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    # ClinicDesk applications
    "accounts.apps.AccountsConfig",
    "clinic.apps.ClinicConfig",
]


# -----------------------------------------------------
# MIDDLEWARE
# -----------------------------------------------------

MIDDLEWARE = [
    "config.middleware.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# -----------------------------------------------------
# URL AND APPLICATION CONFIGURATION
# -----------------------------------------------------

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

ASGI_APPLICATION = "config.asgi.application"


# -----------------------------------------------------
# TEMPLATES
# -----------------------------------------------------

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# -----------------------------------------------------
# DATABASE
# -----------------------------------------------------

DATABASES = {
    "default": {
        **env.db("DATABASE_URL"),
        "CONN_MAX_AGE": 60,  # Reuse database connections for up to 60 seconds.
        "CONN_HEALTH_CHECKS": True,  # Check persistent connections before reusing them.
    }
}


# -----------------------------------------------------
# PASSWORD VALIDATION
# -----------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": ("django.contrib.auth.password_validation.UserAttributeSimilarityValidator"),
    },
    {
        "NAME": ("django.contrib.auth.password_validation.MinimumLengthValidator"),
    },
    {
        "NAME": ("django.contrib.auth.password_validation.CommonPasswordValidator"),
    },
    {
        "NAME": ("django.contrib.auth.password_validation.NumericPasswordValidator"),
    },
]


# -----------------------------------------------------
# INTERNATIONALIZATION
# -----------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# -----------------------------------------------------
# STATIC FILES
# -----------------------------------------------------

STATIC_URL = "static/"


# -----------------------------------------------------
# DEFAULT PRIMARY KEY
# -----------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Custom authentication model
AUTH_USER_MODEL = "accounts.User"


# -----------------------------------------------------
# LOGGING
# -----------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {
            "()": "config.middleware.RequestIDLogFilter",
        },
    },
    "formatters": {
        "console": {
            "format": (
                "%(asctime)s %(levelname)s %(name)s [request_id=%(request_id)s] %(message)s"
            ),
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["request_id"],
            "formatter": "console",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}
