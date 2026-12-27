
# ADR-0003: Use PostgreSQL in Every Environment

## Status
Accepted

## Context
ClinicDesk needs a reliable relational database.
Using different database engines in development, testing, and production can cause inconsistent behavior.

## Decision
Use PostgreSQL in development, testing, and production.
Docker Compose provides PostgreSQL locally so developers can use the same database engine across environments.

## Consequences
Database behavior is more consistent, and production-specific database issues are easier to identify during development.
The downside is that PostgreSQL requires a running database service and more setup than SQLite.

## Alternatives considered
SQLite for local development and testing, with PostgreSQL only in production, was considered.
It was rejected because differences between database engines can cause tests to behave differently from production.
