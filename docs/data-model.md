
# ClinicDesk Data Model

## Overview

This document describes the planned database structure.
Day 7 implements Department, Doctor, and Patient.
WeeklySchedule, TimeOff, and Appointment are planned for future work.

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

## Implementation scope

Implemented today:
- Department
- Doctor
- Patient

Planned for future implementation:
- WeeklySchedule
- TimeOff
- Appointment
