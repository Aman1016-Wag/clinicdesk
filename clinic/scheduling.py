from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .models import TimeOff, WeeklySchedule

KATHMANDU = ZoneInfo("Asia/Kathmandu")


def slots_for(doctor, local_date):
    """Return available appointment start times in Kathmandu timezone."""

    # Check whether the doctor is unavailable on this date.
    is_on_leave = TimeOff.objects.filter(
        doctor=doctor,
        first_date__lte=local_date,
        last_date__gte=local_date,
    ).exists()

    if is_on_leave:
        return []

    # Fetch all schedule blocks for this weekday in one query.
    schedules = WeeklySchedule.objects.filter(
        doctor=doctor,
        weekday=local_date.weekday(),
    ).order_by("start_time")

    slots = []

    for schedule in schedules:
        current = datetime.combine(
            local_date,
            schedule.start_time,
            tzinfo=KATHMANDU,
        )

        end = datetime.combine(
            local_date,
            schedule.end_time,
            tzinfo=KATHMANDU,
        )

        slot_duration = timedelta(minutes=schedule.slot_minutes)

        while current + slot_duration <= end:
            slots.append(current)
            current += slot_duration

    return sorted(slots)
