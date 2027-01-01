import heapq
import random
import time
from datetime import datetime, timedelta
from datetime import time as datetime_time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone
from faker import Faker

from accounts.models import User
from clinic.models import (
    Appointment,
    Department,
    Doctor,
    Patient,
    TimeOff,
    WeeklySchedule,
)

KATHMANDU = ZoneInfo("Asia/Kathmandu")


class Command(BaseCommand):
    help = "Seed ClinicDesk with realistic demo data."

    def add_arguments(self, parser):
        parser.add_argument("--doctors", type=int, default=30)
        parser.add_argument("--patients", type=int, default=10000)
        parser.add_argument("--days", type=int, default=60)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--clear", action="store_true")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo seeding is only allowed when DEBUG=True.")

        doctors_count = options["doctors"]
        patients_count = options["patients"]
        days = options["days"]
        seed = options["seed"]

        if doctors_count < 1:
            raise CommandError("--doctors must be at least 1.")

        if patients_count < 1:
            raise CommandError("--patients must be at least 1.")

        if patients_count < doctors_count:
            raise CommandError("--patients must be greater than or equal to --doctors.")

        if days < 2:
            raise CommandError("--days must be at least 2.")

        started_at = time.perf_counter()

        with transaction.atomic():
            if options["clear"]:
                self._clear_demo_data()
            elif (
                Department.objects.filter(is_demo=True).exists()
                or Doctor.objects.filter(is_demo=True).exists()
                or Patient.objects.filter(is_demo=True).exists()
                or Appointment.objects.filter(is_demo=True).exists()
            ):
                raise CommandError("Demo data already exists. Use --clear to replace it.")

            departments = self._create_departments()
            doctors = self._create_doctors(
                departments,
                doctors_count,
                seed,
            )
            schedules = self._create_schedules(doctors)
            time_off = self._create_time_off(doctors, days, seed)
            patients = self._create_patients(patients_count, seed)
            appointments = self._create_appointments(
                doctors,
                patients,
                days,
                seed,
            )

        elapsed = time.perf_counter() - started_at

        self.stdout.write(self.style.SUCCESS("Demo data created successfully!"))

        self.stdout.write(f"Departments: {len(departments)}")
        self.stdout.write(f"Doctors: {len(doctors)}")
        self.stdout.write(f"Weekly schedules: {len(schedules)}")
        self.stdout.write(f"Time-off records: {len(time_off)}")
        self.stdout.write(f"Patients: {len(patients)}")
        self.stdout.write(f"Appointments: {len(appointments)}")
        self.stdout.write(f"Elapsed time: {elapsed:.2f} seconds")

    def _create_departments(self):
        """Create the departments used by demo doctors."""

        department_names = [
            "Cardiology",
            "Dermatology",
            "ENT",
            "General Medicine",
            "Gynecology",
            "Neurology",
            "Ophthalmology",
            "Orthopedics",
            "Pediatrics",
            "Psychiatry",
        ]

        departments = [
            Department(
                name=name,
                slug=name.lower().replace(" ", "-"),
                is_active=True,
                is_demo=True,
            )
            for name in department_names
        ]

        Department.objects.bulk_create(departments)

        return departments

    def _create_doctors(self, departments, count, seed):
        """Create demo doctor accounts and their doctor profiles."""

        rng = random.Random(seed)
        fake = Faker("en_US")
        fake.seed_instance(seed)

        # Hash the password once and reuse it for every doctor.
        password_hash = make_password("demo-pass")

        users = []

        for index in range(count):
            first_name = fake.first_name()
            last_name = fake.last_name()

            users.append(
                User(
                    email=f"demo.doctor.{seed}.{index}@clinicdesk.example",
                    first_name=first_name,
                    last_name=last_name,
                    full_name=f"{first_name} {last_name}",
                    password=password_hash,
                    is_active=True,
                )
            )

        User.objects.bulk_create(users, batch_size=1000)

        doctors = []

        for index, user in enumerate(users):
            doctors.append(
                Doctor(
                    user=user,
                    department=departments[index % len(departments)],
                    nmc_registration_number=f"9900000000{index:06d}",
                    consultation_fee=Decimal(rng.randrange(500, 2001)),
                    bio=fake.paragraph(),
                    is_active=True,
                    is_demo=True,
                )
            )

        Doctor.objects.bulk_create(doctors, batch_size=1000)

        return doctors

    def _create_schedules(self, doctors):
        """Create weekly schedules for all demo doctors."""

        schedules = []

        for index, doctor in enumerate(doctors):
            # Vary slot duration between doctors.
            slot_minutes = [10, 15, 20][index % 3]

            # Doctors work Monday through Saturday.
            for weekday in range(6):
                schedules.append(
                    WeeklySchedule(
                        doctor=doctor,
                        weekday=weekday,
                        start_time=datetime_time(9, 0),
                        end_time=datetime_time(17, 0),
                        slot_minutes=slot_minutes,
                    )
                )

        WeeklySchedule.objects.bulk_create(
            schedules,
            batch_size=1000,
        )

        return schedules

    def _create_time_off(self, doctors, days, seed):
        """Create a small number of realistic demo time-off records."""

        rng = random.Random(seed + 3)
        today = timezone.localdate()

        past_days = days // 2
        future_days = days - past_days

        dates = [today - timedelta(days=offset) for offset in range(past_days, 0, -1)]
        dates += [today + timedelta(days=offset) for offset in range(1, future_days + 1)]

        working_dates = [date for date in dates if date.weekday() != 6]

        time_off_records = []

        for doctor in doctors[::10]:
            day_off = rng.choice(working_dates)

            time_off_records.append(
                TimeOff(
                    doctor=doctor,
                    first_date=day_off,
                    last_date=day_off,
                    reason="Demo personal leave",
                )
            )

        TimeOff.objects.bulk_create(time_off_records, batch_size=1000)

        return time_off_records

    def _create_patients(self, count, seed):
        """Create demo patients efficiently using bulk_create."""

        rng = random.Random(seed + 1)
        fake = Faker("en_US")
        fake.seed_instance(seed + 1)

        # Fetch all record numbers with one database query.
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT nextval('clinic_patient_record_seq')
                FROM generate_series(1, %s)
                """,
                [count],
            )
            record_numbers = [row[0] for row in cursor.fetchall()]

        patients = []

        for index in range(count):
            patients.append(
                Patient(
                    record_number=f"CD-{record_numbers[index]:06d}",
                    full_name=fake.name(),
                    phone=f"98{index:08d}",
                    date_of_birth=fake.date_of_birth(
                        minimum_age=1,
                        maximum_age=100,
                    ),
                    sex=rng.choice(Patient.Sex.values),
                    is_demo=True,
                )
            )

        Patient.objects.bulk_create(
            patients,
            batch_size=1000,
        )

        return patients

    def _create_appointments(self, doctors, patients, days, seed):
        """Generate appointments from an in-memory doctor slot grid."""

        rng = random.Random(seed + 2)
        today = timezone.localdate()

        past_days = days // 2
        future_days = days - past_days

        dates = [today - timedelta(days=offset) for offset in range(past_days, 0, -1)]
        dates += [today + timedelta(days=offset) for offset in range(1, future_days + 1)]

        # Load all schedules in one query.
        schedules = WeeklySchedule.objects.filter(doctor__in=doctors).values_list(
            "doctor_id",
            "weekday",
            "start_time",
            "end_time",
            "slot_minutes",
        )

        schedule_map = {
            (doctor_id, weekday): (start_time, end_time, slot_minutes)
            for doctor_id, weekday, start_time, end_time, slot_minutes in schedules
        }

        # Load all relevant time-off records in one query.
        time_off_records = TimeOff.objects.filter(
            doctor__in=doctors,
            first_date__lte=max(dates),
            last_date__gte=min(dates),
        ).values_list("doctor_id", "first_date", "last_date")

        time_off_dates = set()

        for doctor_id, first_date, last_date in time_off_records:
            for local_date in dates:
                if first_date <= local_date <= last_date:
                    time_off_dates.add((doctor_id, local_date))

        # Build the complete slot grid in memory.
        slots = []

        for doctor in doctors:
            for local_date in dates:
                if (doctor.pk, local_date) in time_off_dates:
                    continue

                schedule = schedule_map.get((doctor.pk, local_date.weekday()))

                if schedule is None:
                    continue

                start_time, end_time, slot_minutes = schedule

                current = datetime.combine(
                    local_date,
                    start_time,
                    tzinfo=KATHMANDU,
                )
                closing = datetime.combine(
                    local_date,
                    end_time,
                    tzinfo=KATHMANDU,
                )
                duration = timedelta(minutes=slot_minutes)

                while current + duration <= closing:
                    slots.append((doctor, current, current + duration))
                    current += duration

        # Select exactly 60% of the available slots.
        appointment_count = int(len(slots) * 0.60)
        selected_slots = rng.sample(slots, appointment_count)
        selected_slots.sort(key=lambda slot: slot[1])

        # Track the next available time for every patient.
        patient_heap = [
            (
                datetime.min.replace(tzinfo=KATHMANDU),
                rng.random(),
                patient.pk,
            )
            for patient in patients
        ]
        heapq.heapify(patient_heap)

        appointments = []

        for doctor, start, end in selected_slots:
            available_at, tie_breaker, patient_id = heapq.heappop(patient_heap)

            if available_at > start:
                raise CommandError("Not enough available patients for the appointment slots.")

            is_past = start.date() < today

            if is_past:
                status = rng.choices(
                    [
                        Appointment.Status.COMPLETED,
                        Appointment.Status.NO_SHOW,
                        Appointment.Status.CANCELLED,
                    ],
                    weights=[70, 15, 15],
                    k=1,
                )[0]
            else:
                status = rng.choice(
                    [
                        Appointment.Status.BOOKED,
                        Appointment.Status.CONFIRMED,
                    ]
                )

            appointments.append(
                Appointment(
                    doctor=doctor,
                    patient_id=patient_id,
                    start=start,
                    end=end,
                    fee_at_booking=doctor.consultation_fee,
                    status=status,
                    reason="Demo consultation",
                    is_demo=True,
                )
            )

            heapq.heappush(
                patient_heap,
                (end, tie_breaker, patient_id),
            )

        Appointment.objects.bulk_create(
            appointments,
            batch_size=1000,
        )

        return appointments

    def _clear_demo_data(self):
        """Delete only records explicitly marked as demo data."""

        # Delete demo appointments first because they reference
        # doctors and patients.
        appointments, _ = Appointment.objects.filter(is_demo=True).delete()

        # Remember the user accounts belonging to demo doctors.
        demo_doctors = Doctor.objects.filter(is_demo=True)
        demo_doctor_ids = list(demo_doctors.values_list("id", flat=True))
        demo_user_ids = list(demo_doctors.values_list("user_id", flat=True))

        # Remove schedules and time off belonging to demo doctors.
        time_off, _ = TimeOff.objects.filter(doctor_id__in=demo_doctor_ids).delete()

        schedules, _ = WeeklySchedule.objects.filter(doctor_id__in=demo_doctor_ids).delete()

        # Remove demo doctors and patients.
        doctors, _ = demo_doctors.delete()
        patients, _ = Patient.objects.filter(is_demo=True).delete()

        # Remove only the user accounts previously linked to demo doctors.
        users, _ = User.objects.filter(pk__in=demo_user_ids).delete()

        # Remove demo departments after their doctors are gone.
        departments, _ = Department.objects.filter(is_demo=True).delete()

        self.stdout.write(
            self.style.WARNING(
                "Removed demo data: "
                f"{appointments} appointments, "
                f"{doctors} doctors, "
                f"{patients} patients, "
                f"{users} users, "
                f"{departments} departments, "
                f"{schedules} schedules, "
                f"{time_off} time-off records."
            )
        )
