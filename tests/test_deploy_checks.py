import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_production_deploy_checks_pass_without_warnings():
    """Ensure production deployment checks report no warnings."""

    child_environment = os.environ.copy()

    for key in (
        "SECRET_KEY",
        "DEBUG",
        "ALLOWED_HOSTS",
        "CSRF_TRUSTED_ORIGINS",
        "DJANGO_SETTINGS_MODULE",
        "DATABASE_URL",
    ):
        child_environment.pop(key, None)

    child_environment.update(
        {
            "SECRET_KEY": (
                "CI-only-random-secret-2026-ClinicDesk-Testing-Not-For-Production-987654321!abcXYZ"
            ),
            "DATABASE_URL": ("postgres://clinicdesk:ci-only-password@127.0.0.1:5432/clinicdesk"),
            "ALLOWED_HOSTS": "localhost,127.0.0.1",
            "DJANGO_SETTINGS_MODULE": "config.settings.prod",
        }
    )

    result = subprocess.run(
        [
            sys.executable,
            "manage.py",
            "check",
            "--deploy",
            "--fail-level",
            "WARNING",
        ],
        cwd=PROJECT_ROOT,
        env=child_environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, (
        f"Production deployment checks failed:\n{result.stdout}\n{result.stderr}"
    )
