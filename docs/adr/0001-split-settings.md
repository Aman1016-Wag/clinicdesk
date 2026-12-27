
# ADR-0001: Split Django Settings

## Status
Accepted

## Context
ClinicDesk needs different configuration for development, testing, and production.
Using one settings file makes environment-specific configuration harder to manage safely.

## Decision
Split Django settings into base.py, dev.py, prod.py, and test.py.
Shared configuration stays in base.py, while each environment imports and overrides what it needs.

## Consequences
Configuration is easier to organize and production settings can enforce stronger security.
The downside is that multiple settings files introduce additional structure and require careful management of inherited settings.

## Alternatives considered
A single settings.py file with environment variables and conditional statements was considered.
It was rejected because too many conditions can make configuration harder to understand and maintain.
