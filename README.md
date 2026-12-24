# ClinicDesk

ClinicDesk is an appointment booking application for a small clinic, built with Django.

## Features

- Django project setup
- Separate development and production settings
- Environment-based configuration
- Production security settings
- PostgreSQL database with Docker Compose
- Appointment booking functionality (planned)

## Requirements

- Python 3.12 or newer
- Git
- pip

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Aman1016-Wag/clinicdesk.git
cd clinicdesk
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create your local environment file from the example:

```powershell
Copy-Item .env.example .env
```

Generate a new Django secret key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Copy the generated value into `.env`, replacing the placeholder for `SECRET_KEY`.

Your local `.env` should contain:

```env
SECRET_KEY=your-generated-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=
```

**Important:** Never commit `.env` or share your secret key. The `.env` file is excluded through `.gitignore`. Only `.env.example` is committed.

### 5. Apply database migrations

```powershell
python manage.py migrate
```

### 6. Start the development server

```powershell
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

## Settings Configuration

ClinicDesk uses separate Django settings for development and production.

| File | Purpose |
|---|---|
| `config/settings/base.py` | Shared settings used by both environments |
| `config/settings/dev.py` | Local development settings |
| `config/settings/prod.py` | Production settings and security configuration |

**Development**

The `manage.py` file defaults to:

```python
config.settings.dev
```

Use this configuration when running the application locally.

**Production**

The WSGI and ASGI configuration default to:

```python
config.settings.prod
```

Production settings force `DEBUG=False` and enable HTTPS-related security protections, secure cookies, and HSTS.

## Production Environment Variables

Production requires the following environment variables:

- `SECRET_KEY`: A strong, unique Django secret key.
- `DEBUG`: Always `False` in production.
- `ALLOWED_HOSTS`: The domain names allowed to serve the application.
- `CSRF_TRUSTED_ORIGINS`: Trusted HTTPS origins for CSRF protection.

Configure these variables in your production hosting environment. Never use the example secret key in a real deployment.

## Why Production Fails Without Required Configuration

Production settings require an explicitly configured `SECRET_KEY`.
The application raises an `ImproperlyConfigured` exception if the secret is missing.
This prevents Django from silently starting with an empty or insecure secret.
Failing loudly makes configuration mistakes easier to identify before deployment.

## Technology Stack

- Python
- Django 5.2
- django-environ
- PostgreSQL 17
- Docker Compose
- Git and GitHub

## Project Status

Under development as part of a Django learning programme.

## Disclaimer

This is a practice project. Use only fake data. Never store real patient information.

## PostgreSQL Development with Docker Compose

ClinicDesk uses PostgreSQL 17 for local development. Docker Compose manages the database container and its persistent data volume.

### 1. Configure PostgreSQL environment variables

Add the following variables to your local `.env` file:

```env
POSTGRES_DB=clinicdesk
POSTGRES_USER=clinicdesk
POSTGRES_PASSWORD=your-local-password
DATABASE_URL=postgres://clinicdesk:your-local-password@127.0.0.1:5432/clinicdesk
```

Use the same password in both places. Keep your actual `.env` file private and never commit it.

### 2. Start PostgreSQL

Make sure Docker Desktop is running, then execute:

```powershell
docker compose up -d db
```

Check the database container status:

```powershell
docker compose ps
```

Wait until the database reports `healthy`.

### 3. Apply Django migrations

```powershell
python manage.py migrate
```

### 4. Run the test suite

Tests use the PostgreSQL database configured through `DATABASE_URL`.

```powershell
python -m pytest
```

### 5. Start the Django development server

```powershell
python manage.py runserver
```

The database health endpoint is available at:

http://127.0.0.1:8000/healthz/

It returns `{"status": "ok"}` when the database is available and `{"status": "error"}` when the database is unavailable.

### 6. Stop PostgreSQL

To stop the database container while preserving its data:

```powershell
docker compose down
```

To remove the database container and its persistent data volume:

```powershell
docker compose down -v
```

**Warning:** The `-v` option permanently deletes the PostgreSQL data stored in the Compose volume. Use it only when you intentionally want to reset the local database.
