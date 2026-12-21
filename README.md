# ClinicDesk

ClinicDesk is an appointment booking application for a small clinic, built with Django.

## Features

- Django project setup
- SQLite database
- Appointment booking functionality (planned)

## Requirements

- Python 3.12 or newer
- Git

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Aman1016-Wag/clinicdesk.git
cd clinicdesk
```

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Apply database migrations

```bash
python manage.py migrate
```

### 5. Start the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

## Technology Stack

- Python
- Django 5.2
- SQLite
- Git and GitHub

## Project Status

Under development as part of a Django learning programme.

## Disclaimer

This is a practice project. Use only fake data. Never store real patient information.
