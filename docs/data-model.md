
# ClinicDesk Data Model

## Overview

This document describes the planned database structure.
Day 7 implements Department, Doctor, and Patient.
Day 8 implements WeeklySchedule and TimeOff.
Day 9 implements Appointment with PostgreSQL constraints to prevent double booking.
Day 10 adds unique patient record numbers and appointment fee snapshots through staged data migrations.

## Entity Relationship Diagram

```mermaid
erDiagram
    User ||--o| Doctor : "doctor account"
    User ||--o| Patient : "optional patient account"
    Department ||--o{ Doctor : "contains"
    Doctor ||--o{ WeeklySchedule : "has"
    Doctor ||--o{ TimeOff : "requests"
    Doctor ||--o{ Appointment : "handles"
    Patient ||--o{ Appointment : "books"

    Department {
        bigint id PK
        string name UK
        string slug UK
        boolean is_active
    }

    Doctor {
        bigint id PK
        bigint user_id FK,UK
        bigint department_id FK
        string nmc_registration_number UK
        decimal consultation_fee
        text bio
        boolean is_active
    }

    Patient {
        bigint id PK
        string record_number UK
        bigint user_id FK,UK,nullable
        string full_name
        string phone
        date date_of_birth
        string sex
        datetime created_at
        datetime updated_at
    }

    WeeklySchedule {
        bigint id PK
        bigint doctor_id FK
    }

    TimeOff {
        bigint id PK
        bigint doctor_id FK
    }

    Appointment {
        bigint id PK
        bigint doctor_id FK
        bigint patient_id FK
        decimal free_at_booking
    }

    User {
        bigint id PK
        string email UK
    }

```

## Relationships and on_delete decisions

| Relationship | on_delete | Reason |
|---|---|---|
| Doctor → User | PROTECT | Prevent deleting an account linked to a doctor. |
| Doctor → Department | PROTECT | Prevent deleting a department that has doctors. |
| Patient → User | SET_NULL | Preserve patient records if their login account is deleted. |
| WeeklySchedule → Doctor | CASCADE | A doctor's schedules are no longer needed after doctor removal. |
| TimeOff → Doctor | CASCADE | A doctor's time-off records are no longer needed after doctor removal. |
| Appointment → Doctor | PROTECT | Preserve appointment history if a doctor is removed. |
| Appointment → Patient | PROTECT | Preserve appointment history if a patient is removed. |

## Database rules

### Department
- Department names must be unique regardless of letter case.
- Slugs must be unique.

### Doctor
- Each doctor has one user account.
- NMC registration numbers contain digits only and are unique.
- Consultation fees must be between NPR 0 and NPR 10,000.

### Patient
- A login account is optional.
- Phone numbers must contain exactly 10 digits and start with 97 or 98.
- Full name, phone number, and date of birth must be unique together.
- Date of birth cannot be in the future or more than 120 years ago.
- Each patient receives a unique record number in the format `CD-000001`.
- Record numbers are generated using a PostgreSQL sequence.

### Appointment
- Each appointment belongs to one patient and one doctor.
- The end time must be later than the start time.
- A doctor cannot have overlapping active appointments.
- A patient cannot have overlapping active appointments.
- Cancelled appointments do not block a doctor's or patient's time.
- Appointment time ranges use half-open intervals `[start, end)`, allowing appointments to touch without overlapping.
- The consultation fee is captured when the appointment is created.
- Changing a doctor's consultation fee does not change existing appointments.

### Preventing double booking

Application-level overlap checks are useful for early validation, but they cannot guarantee that two requests will not book the same slot. Two requests can query the database at nearly the same time and both find no conflicting appointment. Both requests may then attempt to create an appointment, resulting in a race condition. A Python `clean()` or pre-save check runs before the database write and does not automatically lock the relevant time range. PostgreSQL exclusion constraints enforce the no-overlap rules directly inside the database. These constraints protect against conflicting appointments even when requests execute concurrently. Separate constraints protect both doctors and patients, while cancelled appointments are excluded so their time slots can be reused.

## Implementation scope

Implemented:
- Department
- Doctor
- Patient
- WeeklySchedule
- TimeOff
- Appointment
- Unique patient record numbers
- Appointment fee snapshots
