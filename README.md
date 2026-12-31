# Examination Management Portal (EMP) V2

A web-based examination administration system designed to reduce the
manual work involved in planning and coordinating examinations. The
portal brings administrators, examiners, and students into one
application for managing courses, examinations, examiner assignments,
examination slots, student bookings, evaluation, and result publication.

## Problem Statement

Educational institutions often coordinate examinations through
spreadsheets, email, and manual communication. This makes it difficult
to maintain a reliable view of examination schedules, examiner
availability, slot capacity, student bookings, evaluation criteria, and
published results.

The Examination Management Portal aims to centralise these activities
and provide role-based access to the people involved in the examination
process.

## User Roles

  -----------------------------------------------------------------------
  Role                                Responsibilities
  ----------------------------------- -----------------------------------
  **Admin**                           Manages courses, examinations,
                                      examiner accounts and assignments,
                                      examination slots, students, and
                                      result publication.

  **Examiner**                        Views assigned examinations and
                                      slots, checks booked students, and
                                      evaluates students using the
                                      examination rubric.

  **Student**                         Registers and logs in, views
                                      available examinations and slots,
                                      books an eligible slot, and checks
                                      published results.
  -----------------------------------------------------------------------

## Main Modules

-   **Authentication and role-based access:** Separate access for Admin,
    Examiner, and Student.
-   **Course management:** Maintain course information used by
    examinations.
-   **Examination management:** Create and maintain examinations,
    including their type, duration, maximum marks, and scheduling
    windows.
-   **Examiner management and assignment:** Admin creates examiner
    accounts and assigns examiners to examinations.
-   **Slot management:** Create and manage individual examination
    appointments, including date, time, examiner, capacity, and
    available seats.
-   **Student booking:** Students book an available slot for an
    examination, subject to the booking window and
    one-booking-per-examination rule.
-   **Evaluation:** Examiners record marks and remarks against the
    examination's evaluation criteria.
-   **Result publication:** Admin publishes results for students to
    view.

> **Important scheduling distinction:** An examination is the overall
> assessment (for example, a Machine Learning viva). A slot is a
> specific date-and-time appointment for that examination. Creating an
> examination does not itself create a slot. The examination's
> slot-creation window controls when slots can be arranged; the booking
> window controls when students can reserve them.

## Technology Stack

### Backend

-   Python
-   Flask
-   Flask-SQLAlchemy and SQLAlchemy
-   Flask-Security for authentication and role-based access
-   SQLite
-   Flask-CORS

### Frontend

-   Vue 3
-   Vite
-   Vue Router
-   Pinia
-   Bootstrap for styling

### Background Jobs & Caching

-   Redis (DB 0: Celery broker, DB 1: Celery result backend, DB 2: Flask-Caching)
-   Celery & Celery Beat for daily exam reminders, monthly PDF reports (ReportLab), and async CSV exports
-   MailHog for local SMTP email testing (`127.0.0.1:1025`, Web UI `http://localhost:8025`)


## Prerequisites

Install the following before running the application:

-   Python 3.11 or a compatible version supported by the installed
    backend dependencies.
-   Node.js 22.18+ (or Node.js 24.12+), as specified in
    `frontend/package.json`.
-   npm.
-   Git (optional, for cloning the repository).

## Getting Started

### 1. Clone the repository

``` bash
git clone <your-repository-url>
cd Examination-Management-Portal-V2
```

### 2. Set up the backend

Open a terminal in the project directory:

``` bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**

``` powershell
.\venv\Scripts\Activate.ps1
```

**Windows Command Prompt:**

``` cmd
venv\Scripts\activate
```

**Linux / macOS / WSL:**

``` bash
source venv/bin/activate
```

Install the backend dependencies:

``` bash
pip install -r requirements.txt
```

### 3. Configure the backend

The backend loads its settings from `backend/config.py`. This file is
intentionally excluded from version control because it contains local
configuration and credentials.

If `config.py` is not present after cloning, create it with your own
development-only values:

``` python
class Config:
    SECRET_KEY = 'your-secret-key'
    SECURITY_PASSWORD_SALT = 'your-password-salt'
    SECURITY_PASSWORD_HASH = 'pbkdf2_sha256'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///examination.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECURITY_TOKEN_AUTHENTICATION_HEADER = 'Authentication-Token'

    # Predefined Admin account (created automatically on startup)
    ADMIN_EMAIL = 'admin@email.com'
    ADMIN_PASSWORD = 'your-admin-password'

    # Celery and Redis configuration
    # DB 0: Celery broker | DB 1: Celery result backend | DB 2: Flask-Caching
    CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
    CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/1'
    CELERY_TIMEZONE = 'Asia/Kolkata'
    CELERY_ENABLE_UTC = True

    # MailHog SMTP configuration (local email testing)
    MAIL_SERVER = '127.0.0.1'
    MAIL_PORT = 1025
    MAIL_USE_TLS = False
    MAIL_USERNAME = None
    MAIL_PASSWORD = None
    MAIL_DEFAULT_SENDER = 'noreply@emp.local'

    # Flask-Caching (Redis DB 2)
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_URL = 'redis://127.0.0.1:6379/2'
    CACHE_DEFAULT_TIMEOUT = 300
```

Do not commit real passwords, secret keys, or production credentials.
Change the sample administrator credentials before using the application
beyond local development.

The application initialises the SQLite database and creates the
predefined roles and administrator when the backend starts, according to
the current application setup.

### 4. Start the backend

From the `backend` directory, with the virtual environment activated:

``` bash
python app.py
```

The development API is expected at:

``` text
http://127.0.0.1:5000
```

The root endpoint (`/`) returns a message indicating that the EMP API is
running.

### 5. Set up and start the frontend

Open a second terminal:

``` bash
cd frontend
npm install
npm run dev
```

Vite prints the local frontend URL in the terminal. In the current
development setup, this is normally:

``` text
http://localhost:5173
```

Keep both the Flask backend and the Vite development server running
while using the application.

## Typical Examination Workflow

1.  Admin creates or updates a course.
2.  Admin creates an examination and configures its examination details
    and slot-creation/booking windows.
3.  Admin creates examiner accounts and assigns one or more examiners to
    the examination.
4.  Examination slots are created for specific dates and times and
    associated with an examiner.
5.  Students log in and book an available slot during the booking
    window.
6.  The assigned examiner views the booked students and conducts the
    examination.
7.  The examiner records marks and remarks using the applicable
    evaluation rubric.
8.  Admin publishes the results.
9.  Students view their results after publication.

The exact permissions for creating slots should follow the implemented
workflow in the current branch. The Admin slot-management view should
provide an institution-wide view, while an Examiner view should be
limited to that examiner's assigned examinations and slots.

## Development Notes

-   The frontend communicates with the Flask API through the project's
    API service.
-   The API uses the `Authentication-Token` header for token-based
    authenticated requests.
-   The backend currently uses SQLite for local development.
-   Do not delete the SQLite database to resolve schema changes unless
    you intentionally want to discard its data. Use a suitable migration
    or a deliberate database-rebuild procedure.
-   Keep `backend/config.py`, virtual environments, database files,
    `node_modules`, and build output out of Git.

## Current Development Status

This repository is under active development. Authentication and the
basic role structure have been established, while the examination, slot,
booking, evaluation, and result workflows are being developed and
integrated. The presence of a module in the project description does not
necessarily mean every screen, API endpoint, validation rule, or
background task is complete.

Before a demonstration or deployment, verify the complete workflow with
separate Admin, Examiner, and Student accounts, and confirm that API
permissions and booking/capacity rules are enforced by the backend.

## Future Improvements

-   Complete and validate all role-specific workflows.
-   Add automated tests for API endpoints, permissions, slot capacity,
    and booking constraints.
-   Integrate Redis caching and Celery background jobs.
-   Add audit-friendly handling for cancellations, rescheduling, and
    examiner reassignment.
-   Prepare deployment configuration and user documentation.

## Security

This project is intended for local development and demonstration unless
it has been separately hardened for production. Before deployment:

-   Use strong, unique secrets and administrator credentials.
-   Configure allowed frontend origins explicitly.
-   Use HTTPS.
-   Review authentication, authorisation, input validation, and
    password-hashing settings.
-   Protect database backups and any student or examination data.
-   Do not expose development configuration or debug mode in production.

## Application Workflow

1. **Admin Setup:** Admin logs in, creates courses, examinations (with slot-creation and booking windows), evaluation rubrics, and examiner accounts, and assigns examiners to examinations.
2. **Examiner Slot Creation:** Assigned examiners create examination slots (date, time, capacity, meeting link) during the slot-creation window.
3. **Student Booking:** Students register, update their profile and enrolled courses, browse eligible examinations, and book an available slot during the booking window.
4. **Evaluation & Results:** Examiners evaluate booked students using the examination rubrics and submit marks and remarks. Admin publishes the results so students can view their scores and feedback.
5. **Background Jobs & Caching:** Celery + Redis handle daily 8:00 AM IST exam reminders (via MailHog), Admin-triggered monthly PDF reports (ReportLab), async CSV exports, and Redis API caching.

## Configuration (`backend/config.py`)

`backend/config.py` is git-ignored. Create it locally.


## Running the Application (WSL / Ubuntu)

> **First-time setup:** Install backend dependencies (`cd backend && source venv/bin/activate && pip install -r requirements.txt`) and frontend dependencies (`cd frontend && npm install`).

1. **Redis** (background service — no web UI):
   ```bash
   sudo service redis-server start
   redis-cli ping
   ```
   *(Should return `PONG`.)*

2. **MailHog** (Terminal 1 — Web UI at `http://localhost:8025`, SMTP on `127.0.0.1:1025`):
   ```bash
   ~/go/bin/MailHog
   ```

3. **Celery Worker** (Terminal 2 — must run from `backend/`):
   ```bash
   cd ~/Examination-Management-Portal-V2/backend
   source venv/bin/activate
   celery -A celery_app.celery worker --loglevel=info
   ```

4. **Celery Beat** (Terminal 3 — optional, for daily 8:00 AM IST exam reminders):
   ```bash
   cd ~/Examination-Management-Portal-V2/backend
   source venv/bin/activate
   celery -A celery_app.celery beat --loglevel=info
   ```

5. **Flask Backend** (Terminal 4 — `http://127.0.0.1:5000`):
   ```bash
   cd ~/Examination-Management-Portal-V2/backend
   source venv/bin/activate
   python app.py
   ```

6. **Vue Frontend** (Terminal 5 — `http://localhost:5173`):
   ```bash
   cd ~/Examination-Management-Portal-V2/frontend
   npm run dev
   ```
