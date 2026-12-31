from django.db import migrations
from django.db.models import OuterRef, Subquery


def populate_patient_record_numbers(apps, schema_editor):
    """Assign unique record numbers to existing patients in creation order."""

    Patient = apps.get_model("clinic", "Patient")

    patients = (
        Patient.objects.filter(record_number__isnull=True)
        .order_by("created_at", "pk")
        .iterator(chunk_size=1000)
    )

    with schema_editor.connection.cursor() as cursor:
        for patient in patients:
            cursor.execute("SELECT nextval('clinic_patient_record_seq')")
            sequence_value = cursor.fetchone()[0]

            Patient.objects.filter(pk=patient.pk).update(record_number=f"CD-{sequence_value:06d}")


def reverse_patient_record_numbers(apps, schema_editor):
    """Clear generated record numbers when reversing this migration."""

    Patient = apps.get_model("clinic", "Patient")
    Patient.objects.all().update(record_number=None)


def populate_appointment_fees(apps, schema_editor):
    """Copy each doctor's current consultation fee to their appointments."""

    Appointment = apps.get_model("clinic", "Appointment")
    Doctor = apps.get_model("clinic", "Doctor")

    doctor_fee = Doctor.objects.filter(pk=OuterRef("doctor_id")).values("consultation_fee")[:1]

    Appointment.objects.update(fee_at_booking=Subquery(doctor_fee))


def reverse_appointment_fees(apps, schema_editor):
    """Clear appointment fee snapshots when reversing this migration."""

    Appointment = apps.get_model("clinic", "Appointment")
    Appointment.objects.all().update(fee_at_booking=None)


class Migration(migrations.Migration):
    dependencies = [
        ("clinic", "0004_appointment_fee_at_booking_patient_record_number"),
    ]

    operations = [
        migrations.RunPython(
            populate_patient_record_numbers,
            reverse_patient_record_numbers,
        ),
        migrations.RunPython(
            populate_appointment_fees,
            reverse_appointment_fees,
        ),
    ]
