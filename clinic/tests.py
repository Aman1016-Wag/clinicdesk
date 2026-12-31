from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from clinic.models import Department, Doctor, Patient, normalise_phone
from tests.factories import (
    DepartmentFactory,
    DoctorFactory,
    PatientFactory,
)


@pytest.mark.django_db
def test_department_name_is_case_insensitive_unique():
    DepartmentFactory(name="Cardiology", slug="cardiology")

    with pytest.raises(IntegrityError), transaction.atomic():
        Department.objects.create(
            name="CARDIOLOGY",
            slug="cardiology-uppercase",
        )


@pytest.mark.django_db
def test_doctor_nmc_registration_number_is_unique():
    DoctorFactory(nmc_registration_number="123456")

    with pytest.raises(IntegrityError), transaction.atomic():
        DoctorFactory(nmc_registration_number="123456")


@pytest.mark.django_db
def test_doctor_consultation_fee_database_constraint():
    doctor = DoctorFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        Doctor.objects.filter(pk=doctor.pk).update(consultation_fee=Decimal("-100.00"))


@pytest.mark.parametrize(
    ("raw_phone", "expected"),
    [
        ("9841234567", "9841234567"),
        ("984 123 4567", "9841234567"),
        ("984-1234567", "9841234567"),
        ("+977 984-1234567", "9841234567"),
        ("9712345678", "9712345678"),
        ("9812345678", "9812345678"),
    ],
)
def test_normalise_phone_accepts_valid_numbers(raw_phone, expected):
    assert normalise_phone(raw_phone) == expected


@pytest.mark.parametrize(
    "raw_phone",
    [
        "1234567890",
        "9612345678",
        "984123456",
        "98412345678",
        "+1 9841234567",
        "abc9841234567",
        "",
    ],
)
def test_normalise_phone_rejects_invalid_numbers(raw_phone):
    with pytest.raises(ValidationError):
        normalise_phone(raw_phone)


@pytest.mark.django_db
def test_patient_phone_is_normalized_when_saved():
    patient = PatientFactory(phone="+977 984-1234567")

    patient.refresh_from_db()

    assert patient.phone == "9841234567"


@pytest.mark.django_db
def test_patient_full_clean_rejects_invalid_phone():
    patient = PatientFactory.build(phone="1234567890")

    with pytest.raises(ValidationError):
        patient.full_clean()


@pytest.mark.django_db
def test_patient_name_phone_dob_is_case_insensitive_unique():
    PatientFactory(
        full_name="Ram Sharma",
        phone="9841234567",
        date_of_birth=date(1990, 1, 1),
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        Patient.objects.create(
            full_name="RAM SHARMA",
            phone="9841234567",
            date_of_birth=date(1990, 1, 1),
            sex=Patient.Sex.MALE,
        )


@pytest.mark.django_db
def test_patient_cannot_have_future_date_of_birth():
    patient = PatientFactory.build(date_of_birth=timezone.localdate() + timedelta(days=1))

    with pytest.raises(ValidationError):
        patient.full_clean()


@pytest.mark.django_db
def test_patient_cannot_be_older_than_120_years():
    today = timezone.localdate()

    try:
        oldest_allowed = today.replace(year=today.year - 120)
    except ValueError:
        oldest_allowed = today.replace(
            year=today.year - 120,
            day=28,
        )

    patient = PatientFactory.build(date_of_birth=oldest_allowed - timedelta(days=1))

    with pytest.raises(ValidationError):
        patient.full_clean()


@pytest.mark.django_db
def test_new_patients_receive_unique_record_numbers():
    first_patient = PatientFactory()
    second_patient = PatientFactory()

    assert first_patient.record_number != second_patient.record_number
    assert first_patient.record_number.startswith("CD-")
    assert second_patient.record_number.startswith("CD-")
    assert len(first_patient.record_number) == 9
    assert len(second_patient.record_number) == 9
