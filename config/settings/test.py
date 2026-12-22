"""
Test settings for ClinicDesk.

Provides fast and isolated settings for automated tests.
"""

from .base import *

# Use a fixed key exclusively for automated tests.
SECRET_KEY = "clinicdesk-test-only-secret-key-not-for-production"

# Disable debug mode during tests.
DEBUG = False

# Use a fast password hasher.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Keep test emails in memory instead of sending them.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
