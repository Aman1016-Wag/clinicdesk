import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_production_settings(code, **environment):
    """Run production settings in an isolated Python process."""

    child_environment = os.environ.copy()

    # Remove inherited settings to ensure each test controls its environment.
    for key in ("SECRET_KEY", "DEBUG", "ALLOWED_HOSTS"):
        child_environment.pop(key, None)

    child_environment["DJANGO_SETTINGS_MODULE"] = "config.settings.prod"
    child_environment.update(environment)

    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=PROJECT_ROOT,
        env=child_environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_refuses_to_start_without_secret_key():
    result = run_production_settings(
        "import django; django.setup()",
    )

    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_production_forces_debug_false():
    result = run_production_settings(
        ("import django; django.setup(); from django.conf import settings; print(settings.DEBUG)"),
        SECRET_KEY="test-production-secret-key",
        DEBUG="True",
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False"


def test_production_parses_allowed_hosts():
    result = run_production_settings(
        (
            "import django; django.setup(); "
            "from django.conf import settings; "
            "print('|'.join(settings.ALLOWED_HOSTS))"
        ),
        SECRET_KEY="test-production-secret-key",
        ALLOWED_HOSTS="a.example,b.example",
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "a.example|b.example"
