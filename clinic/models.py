import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeBoundary, RangeOperators
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import connection, models
from django.db.models import Func, Q
from django.db.models.functions import Lower
from django.utils import timezone


def normalise_phone(value):
    """Normalize valid Nepali mobile numbers to 10 digits."""

    if not isinstance(value, str):
        raise ValidationError("Phone number must be text.")

    value = value.strip()

    if not re.fullmatch(r"\+?[0-9\s-]+", value):
        raise ValidationError("Enter a valid Nepali mobile number.")

    phone = re.sub(r"[\s-]", "", value)

    if phone.startswith("+977"):
        phone = phone[4:]

    if not re.fullmatch(r"(97|98)[0-9]{8}", phone):
        raise ValidationError("Phone number must be 10 digits and start with 97 or 98.")

    return phone


def next_patient_record_number():
    """Generate a unique patient record number using a PostgreSQL sequence."""

    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval('clinic_patient_record_seq')")
        sequence_value = cursor.fetchone()[0]

    return f"CD-{sequence_value:06d}"


class TsTzRange(Func):
    """Build a PostgreSQL timestamp-with-time-zone range."""

    function = "TSTZRANGE"
    output_field = DateTimeRangeField()


class Department(models.Model):
    """A medical department within ClinicDesk."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="clinic_department_name_ci_unique",
            ),
        ]
        ordering = ["name"]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    """A doctor linked to a ClinicDesk user account."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="doctor_profile",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="doctors",
    )
    nmc_registration_number = models.CharField(
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[0-9]+\Z",
                message="NMC registration number must contain digits only.",
            ),
        ],
    )
    consultation_fee = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    bio = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(consultation_fee__gte=0) & Q(consultation_fee__lte=10000),
                name="clinic_doctor_fee_0_10000",
            ),
        ]
        ordering = ["user__email"]

    def __str__(self):
        return f"{self.user.email} - {self.department.name}"


class Patient(models.Model):
    """A patient who may optionally have a login account."""

    class Sex(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"
        PREFER_NOT_TO_SAY = "prefer_not_to_say", "Prefer not to say"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
    )
    record_number = models.CharField(
        max_length=9,
        unique=True,
        default=next_patient_record_number,
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(
        max_length=10,
        validators=[
            RegexValidator(
                regex=r"^(97|98)[0-9]{8}\Z",
                message="Enter a valid 10-digit Nepali mobile number.",
            ),
        ],
    )

    date_of_birth = models.DateField()
    sex = models.CharField(max_length=20, choices=Sex.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("full_name"),
                "phone",
                "date_of_birth",
                name="clinic_patient_name_phone_dob_ci_unique",
            ),
            models.CheckConstraint(
                condition=Q(phone__regex=r"^(97|98)[0-9]{8}$"),
                name="clinic_patient_phone_valid",
            ),
        ]
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name

    def save(self, *args, **kwargs):
        """Normalize phone numbers before saving."""
        if self.phone:
            self.phone = normalise_phone(self.phone)

        super().save(*args, **kwargs)

    def clean_fields(self, exclude=None):
        """Normalize phone before field validators run."""
        if self.phone:
            try:
                self.phone = normalise_phone(self.phone)
            except ValidationError as exc:
                raise ValidationError({"phone": exc.messages}) from exc

        super().clean_fields(exclude=exclude)

    def clean(self):
        """Validate the patient's date of birth."""
        super().clean()

        if not self.date_of_birth:
            return

        today = timezone.localdate()

        if self.date_of_birth > today:
            raise ValidationError({"date_of_birth": "Date of birth cannot be in the future."})

        try:
            oldest_allowed = today.replace(year=today.year - 120)
        except ValueError:
            oldest_allowed = today.replace(
                year=today.year - 120,
                day=28,
            )

        if self.date_of_birth < oldest_allowed:
            raise ValidationError({"date_of_birth": "Patient cannot be older than 120 years."})


class WeeklySchedule(models.Model):
    """A doctor's recurring weekly working schedule."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="weekly_schedules",
    )
    weekday = models.IntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_minutes = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=models.F("start_time")),
                name="clinic_schedule_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(slot_minutes__in=[10, 15, 20, 30]),
                name="clinic_schedule_valid_slot_minutes",
            ),
            models.CheckConstraint(
                condition=(Q(start_time__gte="06:00") & Q(end_time__lte="21:00")),
                name="clinic_schedule_hours_06_21",
            ),
        ]

    def __str__(self):
        return f"{self.doctor} - {self.get_weekday_display()} ({self.start_time}-{self.end_time})"

    def clean(self):
        """Validate schedule duration and prevent overlapping blocks."""
        super().clean()

        if (
            self.doctor_id is None
            or self.weekday is None
            or self.start_time is None
            or self.end_time is None
            or self.slot_minutes is None
            or self.slot_minutes <= 0
        ):
            return

        if self.end_time <= self.start_time:
            return

        duration_minutes = (self.end_time.hour * 60 + self.end_time.minute) - (
            self.start_time.hour * 60 + self.start_time.minute
        )

        if duration_minutes % self.slot_minutes != 0:
            raise ValidationError(
                {"slot_minutes": ("Schedule duration must be a whole number of slots.")}
            )

        overlapping = WeeklySchedule.objects.filter(
            doctor_id=self.doctor_id,
            weekday=self.weekday,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        )

        if self.pk:
            overlapping = overlapping.exclude(pk=self.pk)

        if overlapping.exists():
            raise ValidationError(
                {"start_time": ("This schedule overlaps another block for this doctor.")}
            )


class TimeOff(models.Model):
    """A period when a doctor is unavailable."""

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="time_off_periods",
    )
    first_date = models.DateField()
    last_date = models.DateField()
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["first_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(last_date__gte=models.F("first_date")),
                name="clinic_time_off_valid_date_range",
            ),
        ]

    def __str__(self):
        return f"{self.doctor} - {self.first_date} to {self.last_date}"


class AppointmentQuerySet(models.QuerySet):
    """Custom queryset methods for appointments."""

    def active(self):
        """Return appointments that have not been cancelled."""
        return self.exclude(status=Appointment.Status.CANCELLED)

    def upcoming(self, now):
        """Return active appointments starting at or after now."""
        return self.active().filter(start__gte=now).order_by("start")

    def overlapping(self, start, end):
        """Return active appointments overlapping the given time range."""
        return self.active().filter(start__lt=end, end__gt=start)

    def for_local_day(self, local_date):
        """Return appointments starting on a Kathmandu calendar day."""
        kathmandu = ZoneInfo("Asia/Kathmandu")
        day_start = datetime.combine(local_date, time.min, tzinfo=kathmandu)
        next_day_start = datetime.combine(
            local_date + timedelta(days=1),
            time.min,
            tzinfo=kathmandu,
        )
        return self.filter(start__gte=day_start, start__lt=next_day_start)


class Appointment(models.Model):
    """A patient appointment with a doctor."""

    class Status(models.TextChoices):
        BOOKED = "booked", "Booked"
        CONFIRMED = "confirmed", "Confirmed"
        CHECKED_IN = "checked_in", "Checked in"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        NO_SHOW = "no_show", "No show"

    patient = models.ForeignKey(
        "clinic.Patient",
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    doctor = models.ForeignKey(
        "clinic.Doctor",
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    start = models.DateTimeField()
    end = models.DateTimeField()
    fee_at_booking = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.BOOKED,
    )
    reason = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_appointments",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_demo = models.BooleanField(default=False)

    objects = AppointmentQuerySet.as_manager()

    class Meta:
        ordering = ["start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=models.F("start")),
                name="appointment_end_after_start",
            ),
            ExclusionConstraint(
                name="exclude_overlapping_doctor_appointments",
                expressions=[
                    ("doctor", RangeOperators.EQUAL),
                    (
                        TsTzRange("start", "end", RangeBoundary()),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status="cancelled"),
            ),
            ExclusionConstraint(
                name="exclude_overlapping_patient_appointments",
                expressions=[
                    ("patient", RangeOperators.EQUAL),
                    (
                        TsTzRange("start", "end", RangeBoundary()),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status="cancelled"),
            ),
        ]
        indexes = [
            models.Index(fields=["doctor", "start"], name="appt_doctor_start_idx"),
            models.Index(fields=["patient", "start"], name="appt_patient_start_idx"),
        ]

    def __str__(self):
        return f"{self.patient} with {self.doctor} at {self.start}"

    def save(self, *args, **kwargs):
        """Capture the doctor's current fee when creating an appointment."""

        if self._state.adding and self.fee_at_booking is None:
            self.fee_at_booking = self.doctor.consultation_fee

        super().save(*args, **kwargs)
