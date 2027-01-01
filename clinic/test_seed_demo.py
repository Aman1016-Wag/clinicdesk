from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

from clinic.models import (
    Appointment,
    Department,
    Doctor,
    Patient,
    TimeOff,
    WeeklySchedule,
)


def run_seed(patients=50, clear=False, debug=True):
    """Run the demo seeding command with consistent test options."""

    with override_settings(DEBUG=debug):
        call_command(
            "seed_demo",
            doctors=2,
            patients=patients,
            days=4,
            seed=42,
            clear=clear,
            stdout=StringIO(),
        )


def demo_data_snapshot():
    """Return generated demo data without database-generated IDs."""

    return {
        "departments": list(
            Department.objects.filter(is_demo=True)
            .order_by("name")
            .values_list("name", "slug", "is_active")
        ),
        "doctors": list(
            Doctor.objects.filter(is_demo=True)
            .order_by("user__email")
            .values_list(
                "user__email",
                "user__first_name",
                "user__last_name",
                "department__name",
                "nmc_registration_number",
                "consultation_fee",
            )
        ),
        "patients": list(
            Patient.objects.filter(is_demo=True)
            .order_by("phone")
            .values_list("full_name", "phone", "date_of_birth", "sex")
        ),
        "schedules": list(
            WeeklySchedule.objects.filter(doctor__is_demo=True)
            .order_by("doctor__user__email", "weekday")
            .values_list(
                "doctor__user__email",
                "weekday",
                "start_time",
                "end_time",
                "slot_minutes",
            )
        ),
        "time_off": list(
            TimeOff.objects.filter(doctor__is_demo=True)
            .order_by("doctor__user__email", "first_date")
            .values_list(
                "doctor__user__email",
                "first_date",
                "last_date",
                "reason",
            )
        ),
        "appointments": list(
            Appointment.objects.filter(is_demo=True)
            .order_by("start", "doctor__user__email")
            .values_list(
                "doctor__user__email",
                "patient__phone",
                "start",
                "end",
                "status",
                "fee_at_booking",
                "reason",
            )
        ),
    }


@pytest.mark.django_db
def test_same_seed_produces_identical_demo_data():
    run_seed()
    first_snapshot = demo_data_snapshot()

    run_seed(clear=True)
    second_snapshot = demo_data_snapshot()

    assert first_snapshot == second_snapshot


@pytest.mark.django_db
def test_seed_demo_refuses_to_run_when_debug_is_false():
    with pytest.raises(CommandError, match="DEBUG=True"):
        run_seed(debug=False)


@pytest.mark.django_db
def test_seed_demo_refuses_existing_data_without_clear():
    run_seed()

    with pytest.raises(CommandError, match="Use --clear"):
        run_seed()


@pytest.mark.django_db
def test_query_count_does_not_grow_with_patient_count():
    # Prepare demo data so both measurements include the same cleanup work.
    run_seed()

    with CaptureQueriesContext(connection) as small_queries:
        run_seed(patients=50, clear=True)

    with CaptureQueriesContext(connection) as large_queries:
        run_seed(patients=500, clear=True)

    assert len(large_queries) <= len(small_queries) + 2
