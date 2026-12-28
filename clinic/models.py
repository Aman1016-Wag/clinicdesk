import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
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


class Department(models.Model):
    """A medical department within ClinicDesk."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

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
