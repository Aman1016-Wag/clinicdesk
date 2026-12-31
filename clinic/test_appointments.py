from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.db import IntegrityError, transaction

from clinic.models import Appointment
from tests.factories import DoctorFactory, PatientFactory

pytestmark = pytest.mark.django_db

KATHMANDU = ZoneInfo("Asia/Kathmandu")


@pytest.fixture
def appointment_data():
    doctor = DoctorFactory()
    patient = PatientFactory()
    start = datetime(2026, 12, 30, 10, 0, tzinfo=KATHMANDU)
    end = start + timedelta(minutes=30)

    return {
        "doctor": doctor,
        "patient": patient,
        "start": start,
        "end": end,
    }


def test_overlapping_doctor_appointments_are_rejected(appointment_data):
    Appointment.objects.create(**appointment_data)

    overlapping = {
        **appointment_data,
        "start": appointment_data["start"] + timedelta(minutes=15),
        "end": appointment_data["end"] + timedelta(minutes=15),
    }

    with pytest.raises(IntegrityError), transaction.atomic():
        Appointment.objects.create(**overlapping)


def test_touching_doctor_appointments_are_allowed(appointment_data):
    Appointment.objects.create(**appointment_data)

    touching = {
        **appointment_data,
        "start": appointment_data["end"],
        "end": appointment_data["end"] + timedelta(minutes=30),
    }

    appointment = Appointment.objects.create(**touching)

    assert appointment.pk is not None


def test_cancelled_appointment_does_not_block_time(appointment_data):
    Appointment.objects.create(
        **appointment_data,
        status=Appointment.Status.CANCELLED,
    )

    appointment = Appointment.objects.create(**appointment_data)

    assert appointment.status == Appointment.Status.BOOKED


def test_different_doctors_can_have_appointments_at_same_time(appointment_data):
    Appointment.objects.create(**appointment_data)

    another_doctor = DoctorFactory()
    another_patient = PatientFactory()

    appointment = Appointment.objects.create(
        **{
            **appointment_data,
            "doctor": another_doctor,
            "patient": another_patient,
        }
    )

    assert appointment.pk is not None


def test_patient_cannot_have_two_simultaneous_appointments(appointment_data):
    Appointment.objects.create(**appointment_data)

    another_doctor = DoctorFactory()

    overlapping = {
        **appointment_data,
        "doctor": another_doctor,
    }

    with pytest.raises(IntegrityError), transaction.atomic():
        Appointment.objects.create(**overlapping)


def test_appointment_end_must_be_after_start(appointment_data):
    invalid_appointment = {
        **appointment_data,
        "end": appointment_data["start"],
    }

    with pytest.raises(IntegrityError), transaction.atomic():
        Appointment.objects.create(**invalid_appointment)


def test_for_local_day_uses_kathmandu_boundaries(appointment_data):
    target_date = appointment_data["start"].date()

    previous_day_late = datetime(2026, 12, 29, 23, 59, tzinfo=KATHMANDU)
    target_day_early = datetime(2026, 12, 30, 0, 10, tzinfo=KATHMANDU)

    previous_day_patient = PatientFactory()
    early_patient = PatientFactory()

    previous_day_doctor = DoctorFactory()
    early_day_doctor = DoctorFactory()

    Appointment.objects.create(
        **{
            **appointment_data,
            "doctor": previous_day_doctor,
            "patient": previous_day_patient,
            "start": previous_day_late,
            "end": previous_day_late + timedelta(minutes=15),
        }
    )

    early_appointment = Appointment.objects.create(
        **{
            **appointment_data,
            "doctor": early_day_doctor,
            "patient": early_patient,
            "start": target_day_early,
            "end": target_day_early + timedelta(minutes=15),
        }
    )

    appointments = Appointment.objects.for_local_day(target_date)

    assert early_appointment in appointments
    assert not appointments.filter(patient=previous_day_patient).exists()


def test_appointment_queryset_methods(appointment_data):
    appointment = Appointment.objects.create(**appointment_data)

    cancelled = Appointment.objects.create(
        **{
            **appointment_data,
            "doctor": DoctorFactory(),
            "patient": PatientFactory(),
            "status": Appointment.Status.CANCELLED,
        }
    )

    now = appointment_data["start"] - timedelta(minutes=10)

    assert appointment in Appointment.objects.active()
    assert cancelled not in Appointment.objects.active()

    assert appointment in Appointment.objects.upcoming(now)

    overlapping = Appointment.objects.overlapping(
        appointment_data["start"] - timedelta(minutes=5),
        appointment_data["end"] + timedelta(minutes=5),
    )
    assert appointment in overlapping


def test_appointment_fee_is_preserved_when_doctor_fee_changes(appointment_data):
    appointment = Appointment.objects.create(**appointment_data)

    assert appointment.fee_at_booking == appointment_data["doctor"].consultation_fee

    appointment_data["doctor"].consultation_fee = "800.00"
    appointment_data["doctor"].save()

    appointment.refresh_from_db()

    assert appointment.fee_at_booking == 500
