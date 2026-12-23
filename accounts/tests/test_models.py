import pytest
from django.db import IntegrityError, transaction

from accounts.models import User
from accounts.tests.factories import UserFactory


@pytest.mark.django_db
def test_user_password_is_hashed():
    user = User.objects.create_user(
        email="password@example.com",
        password="TestPass123!",
    )

    assert user.password != "TestPass123!"
    assert user.check_password("TestPass123!")


@pytest.mark.django_db
def test_user_factory_creates_user_with_hashed_password():
    user = UserFactory()

    assert user.email.endswith("@example.com")
    assert user.check_password("TestPass123!")


@pytest.mark.django_db
def test_create_user_normalizes_email():
    user = User.objects.create_user(
        email="  TEST@Example.COM  ",
        password="TestPass123!",
    )

    assert user.email == "test@example.com"


@pytest.mark.django_db
def test_create_user_rejects_empty_email():
    with pytest.raises(ValueError, match="email address"):
        User.objects.create_user(
            email="   ",
            password="TestPass123!",
        )


@pytest.mark.django_db
def test_create_superuser_sets_admin_permissions():
    user = User.objects.create_superuser(
        email="admin@example.com",
        password="AdminPass123!",
    )

    assert user.is_staff is True
    assert user.is_superuser is True
    assert user.is_active is True


@pytest.mark.django_db
def test_create_superuser_rejects_is_staff_false():
    with pytest.raises(ValueError, match="is_staff=True"):
        User.objects.create_superuser(
            email="invalid@example.com",
            password="TestPass123!",
            is_staff=False,
        )


@pytest.mark.django_db
def test_database_rejects_case_insensitive_duplicate_emails():
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.bulk_create(
            [
                User(email="duplicate@example.com"),
                User(email="DUPLICATE@example.com"),
            ]
        )
