from unittest.mock import patch

import pytest
from django.db import OperationalError
from django.urls import reverse


@pytest.mark.django_db
def test_healthz_returns_200_when_database_is_available(client):
    response = client.get(reverse("healthz"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_healthz_returns_503_when_database_fails(client):
    with patch(
        "config.health.connection.cursor",
        side_effect=OperationalError("private database details"),
    ):
        response = client.get(reverse("healthz"))

    assert response.status_code == 503
    assert response.json() == {"status": "error"}


@pytest.mark.django_db
def test_healthz_does_not_expose_database_exception(client):
    database_error_message = "private database details"

    with patch(
        "config.health.connection.cursor",
        side_effect=OperationalError(database_error_message),
    ):
        response = client.get(reverse("healthz"))

    assert database_error_message not in response.content.decode()


@pytest.mark.django_db
def test_healthz_disables_caching(client):
    response = client.get(reverse("healthz"))

    assert "no-store" in response["Cache-Control"]
