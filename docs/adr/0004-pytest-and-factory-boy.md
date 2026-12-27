
# ADR-0004: Use pytest and factory_boy for Testing

## Status
Accepted

## Context
ClinicDesk needs automated tests that are readable, maintainable, and easy to extend.
Tests also need realistic user and application data without repeated manual setup.

## Decision
Use pytest with pytest-django for running Django tests.
Use factory_boy to create reusable test objects and related data.

## Consequences
Tests are easier to organize, reuse, and maintain.
The downside is additional development dependencies and the need to learn pytest fixtures and factory patterns.

## Alternatives considered
Django's built-in unittest framework with manually created test objects was considered.
It was rejected because reusable factories and pytest fixtures provide a more convenient approach for this project.
