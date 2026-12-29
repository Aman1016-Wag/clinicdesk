# ruff: noqa: S101

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from clinic.models import WeeklySchedule
from clinic.scheduling import slots_for
from tests.factories import DoctorFactory, TimeOffFactory, WeeklyScheduleFactory

KATHMANDU = ZoneInfo("Asia/Kathmandu")


@pytest.mark.django_db
def test_slots_are_generated_in_kathmandu_timezone():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_minutes=15,
    )

    slots = slots_for(doctor, date(2026, 12, 28))

    assert len(slots) == 4
    assert slots[0] == datetime(2026, 12, 28, 9, 0, tzinfo=KATHMANDU)
    assert slots[0].utcoffset() is not None
    assert slots[0].astimezone(UTC).strftime("%H:%M") == "03:15"


@pytest.mark.django_db
def test_two_schedule_blocks_generate_sorted_slots():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(14, 0),
        end_time=time(15, 0),
        slot_minutes=30,
    )
    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_minutes=30,
    )

    slots = slots_for(doctor, date(2026, 12, 28))

    assert [slot.strftime("%H:%M") for slot in slots] == [
        "09:00",
        "09:30",
        "14:00",
        "14:30",
    ]


@pytest.mark.django_db
@pytest.mark.parametrize("off_date", [date(2026, 12, 29), date(2026, 12, 30)])
def test_slots_are_empty_during_time_off(off_date):
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.TUESDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_minutes=15,
    )

    TimeOffFactory(
        doctor=doctor,
        first_date=date(2026, 12, 29),
        last_date=date(2026, 12, 30),
    )

    assert slots_for(doctor, off_date) == []


@pytest.mark.django_db
def test_slots_for_day_without_schedule_returns_empty_list():
    doctor = DoctorFactory()

    assert slots_for(doctor, date(2026, 12, 28)) == []


@pytest.mark.django_db
def test_slots_for_uses_at_most_two_queries(django_assert_max_num_queries):
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
        slot_minutes=15,
    )
    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(14, 0),
        end_time=time(17, 0),
        slot_minutes=15,
    )

    with django_assert_max_num_queries(2):
        slots = slots_for(doctor, date(2026, 12, 28))

    assert len(slots) == 24


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("start", "end", "should_overlap"),
    [
        (time(8, 0), time(9, 30), True),  # Before, partial overlap
        (time(11, 30), time(13, 0), True),  # After, partial overlap
        (time(7, 0), time(9, 0), False),  # Touching on left
        (time(12, 0), time(14, 0), False),  # Touching on right
        (time(9, 30), time(11, 30), True),  # Inside
        (time(8, 0), time(13, 0), True),  # Around
        (time(9, 0), time(12, 0), True),  # Equal
    ],
)
def test_schedule_overlap_cases(start, end, should_overlap):
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
        slot_minutes=15,
    )

    candidate = WeeklyScheduleFactory.build(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=start,
        end_time=end,
        slot_minutes=15,
    )

    if should_overlap:
        with pytest.raises(ValidationError):
            candidate.full_clean()
    else:
        candidate.full_clean()


@pytest.mark.django_db
def test_saving_same_schedule_again_does_not_overlap_itself():
    schedule = WeeklyScheduleFactory()

    schedule.full_clean()
    schedule.save()

    assert WeeklySchedule.objects.filter(pk=schedule.pk).count() == 1


@pytest.mark.django_db
def test_schedule_rejects_uneven_slot_duration():
    doctor = DoctorFactory()

    schedule = WeeklyScheduleFactory.build(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 10),
        slot_minutes=15,
    )

    with pytest.raises(ValidationError) as exc_info:
        schedule.full_clean()

    assert "slot_minutes" in exc_info.value.message_dict


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("start", "end", "slot_minutes"),
    [
        (time(10, 0), time(9, 0), 15),  # End before start
        (time(9, 0), time(10, 0), 25),  # Invalid slot length
        (time(5, 0), time(10, 0), 15),  # Before 06:00
        (time(9, 0), time(22, 0), 15),  # After 21:00
    ],
)
def test_weekly_schedule_database_constraints(start, end, slot_minutes):
    doctor = DoctorFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        WeeklySchedule.objects.create(
            doctor=doctor,
            weekday=WeeklySchedule.Weekday.MONDAY,
            start_time=start,
            end_time=end,
            slot_minutes=slot_minutes,
        )


@pytest.mark.django_db
def test_time_off_database_constraint_rejects_invalid_date_range():
    doctor = DoctorFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        TimeOffFactory.create(
            doctor=doctor,
            first_date=date(2026, 12, 30),
            last_date=date(2026, 12, 29),
        )
