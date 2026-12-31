from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.mark.django_db(transaction=True)
def test_patient_numbers_and_appointment_fees_are_backfilled():
    migrate_from = [("clinic", "0003_appointment")]
    migrate_to = [("clinic", "0006_alter_appointment_fee_at_booking_and_more")]

    executor = MigrationExecutor(connection)

    try:
        executor.migrate(migrate_from)

        old_apps = executor.loader.project_state(migrate_from).apps

        User = old_apps.get_model("accounts", "User")
        Department = old_apps.get_model("clinic", "Department")
        Doctor = old_apps.get_model("clinic", "Doctor")
        Patient = old_apps.get_model("clinic", "Patient")
        Appointment = old_apps.get_model("clinic", "Appointment")

        user = User.objects.create(
            email="migration-doctor@example.com",
            password="!",  # noqa: S106
            full_name="Migration Doctor",
        )

        department = Department.objects.create(
            name="Migration Test",
            slug="migration-test",
        )

        doctor = Doctor.objects.create(
            user=user,
            department=department,
            nmc_registration_number="987654",
            consultation_fee=Decimal("750.00"),
        )

        first_patient = Patient.objects.create(
            full_name="First Migration Patient",
            phone="9841234567",
            date_of_birth=datetime(1990, 1, 1).date(),
            sex="male",
        )

        second_patient = Patient.objects.create(
            full_name="Second Migration Patient",
            phone="9812345678",
            date_of_birth=datetime(1992, 2, 2).date(),
            sex="female",
        )

        appointment = Appointment.objects.create(
            patient=first_patient,
            doctor=doctor,
            start=datetime(2027, 1, 5, 4, 15, tzinfo=UTC),
            end=datetime(2027, 1, 5, 4, 45, tzinfo=UTC),
        )

        executor = MigrationExecutor(connection)
        executor.migrate(migrate_to)

        new_apps = executor.loader.project_state(migrate_to).apps

        NewPatient = new_apps.get_model("clinic", "Patient")
        NewAppointment = new_apps.get_model("clinic", "Appointment")

        migrated_patients = NewPatient.objects.order_by("id")
        migrated_first = migrated_patients.get(pk=first_patient.pk)
        migrated_second = migrated_patients.get(pk=second_patient.pk)

        assert migrated_first.record_number.startswith("CD-")
        assert migrated_second.record_number.startswith("CD-")
        assert migrated_first.record_number != migrated_second.record_number

        migrated_appointment = NewAppointment.objects.get(pk=appointment.pk)

        assert migrated_appointment.fee_at_booking == Decimal("750.00")

    finally:
        MigrationExecutor(connection).migrate(migrate_to)
