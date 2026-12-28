from datetime import date

import factory
from django.contrib.auth.hashers import make_password
from django.utils.text import slugify

from accounts.models import User
from clinic.models import Department, Doctor, Patient


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    password = factory.LazyFunction(lambda: make_password("test-password"))


class DepartmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Department

    name = factory.Sequence(lambda n: f"Department {n}")
    slug = factory.LazyAttribute(lambda obj: slugify(obj.name))
    is_active = True


class DoctorFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Doctor

    user = factory.SubFactory(UserFactory)
    department = factory.SubFactory(DepartmentFactory)
    nmc_registration_number = factory.Sequence(lambda n: str(100000 + n))
    consultation_fee = "500.00"
    bio = "Experienced medical professional."
    is_active = True


class PatientFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Patient

    full_name = factory.Sequence(lambda n: f"Patient {n}")
    phone = factory.Sequence(lambda n: f"984{n:07d}")
    date_of_birth = date(1990, 1, 1)
    sex = Patient.Sex.MALE
