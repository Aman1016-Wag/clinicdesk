# Why ClinicDesk Uses a Custom User Model

Changing AUTH_USER_MODEL after migrations have been applied can be difficult.
Existing foreign keys and many-to-many relationships may depend on auth.User.
Django cannot automatically move existing user data to a new user model.
A live project would need a planned schema and data migration.
We would back up the database and preserve user IDs, passwords, and permissions.
We would also update relationships and carefully manage migration dependencies.
The migration would be tested on a database copy before production deployment.
For this training project, resetting is safe because there is no real user data.
No committed application migrations depend on auth.User.
