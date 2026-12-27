
# ADR-0002: Custom User Model with Email Login

## Status
Accepted

## Context
ClinicDesk uses email addresses as the primary identity for user accounts.
Django's default user model uses a username-based authentication approach.

## Decision
Create a custom User model in the accounts application.
Use a unique email address as the login identifier by setting USERNAME_FIELD to "email".

## Consequences
Users can log in with their email addresses, and account behavior can be customized as the project grows.
The downside is additional implementation and maintenance work compared with Django's built-in user model.

## Alternatives considered
Django's default username-based User model was considered.
It was rejected because it does not directly match the project's email-based login requirement.
