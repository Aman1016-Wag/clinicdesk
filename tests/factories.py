from datetime import date, time

import factory
from django.contrib.auth.hashers import make_password
from django.utils.text import slugify

from accounts.models import User
from clinic.models import (
    Department,
    Doctor,
    Patient,
    TimeOff,
    WeeklySchedule,
)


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


class WeeklyScheduleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = WeeklySchedule

    doctor = factory.SubFactory(DoctorFactory)
    weekday = WeeklySchedule.Weekday.MONDAY
    start_time = time(9, 0)
    end_time = time(10, 0)
    slot_minutes = 15


class TimeOffFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = TimeOff

    doctor = factory.SubFactory(DoctorFactory)
    first_date = date(2026, 12, 29)
    last_date = date(2026, 12, 30)
    reason = "Personal leave"
