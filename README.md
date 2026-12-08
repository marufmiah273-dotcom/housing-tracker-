# Repair Compliance Tracker

A Django application for tenants to report housing repairs, housing officers to assign contractors, contractors to update repair progress, and managers to monitor repair deadlines and compliance.

> **Member 3 documentation** (setup, testing, security, deployment, GitHub workflow,
> demonstration, AI disclosure) is in [`docs/member3/`](docs/member3/). Start with
> [`Setup_Guide.md`](docs/member3/Setup_Guide.md).

## Stack

Python, Django, PostgreSQL, HTML/CSS/JavaScript, pytest and GitHub Actions.

## Windows + VS Code installation

Requirements: Windows 10/11, Python 3.13 (used by CI), PostgreSQL 16/17 and VS Code.

1. Extract the ZIP and open its folder in VS Code.
2. Open Terminal → New Terminal (PowerShell).
3. Create and activate a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again.

4. Install packages:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5. Create a PostgreSQL database named `housing_tracker` using pgAdmin or `psql`. Do not drop or reset an existing database.
6. Copy and edit the environment file:

```powershell
Copy-Item .env.example .env
```

The settings module loads simple `.env` key/value entries using Python's standard library. No extra dotenv package is required. `.env` is excluded from Git.

7. Apply migrations, check the project and create an administrator:

```powershell
python manage.py migrate
python manage.py check
python manage.py createsuperuser
```

8. Run the server:

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/`; admin is at `/admin/`. Create application groups named Tenant, Housing Officer, Contractor and Manager, then add users to the correct group. Django admin access separately requires `is_staff` (or superuser).

## Tests

```powershell
python manage.py test
python -m pytest -q
.\tools\verify_member3.ps1     # runs check, migrations check, migrate and all tests; saves the output
```

Use a reachable PostgreSQL database and a database account allowed to create test databases. Never run tests against production data.

## Notifications and alerts

The Notifications page lists each user's own notifications (title, message, time, read/unread) with an Unread filter, pages of 20, **Mark as read**, **Mark all as read** and **View case** (which opens the right page for the user's role). The menu shows the unread count. Viewing the page does not mark anything read.

In-app alerts respect each user's **App alerts** preference. Emails respect **Email updates** and require an email address. Development uses Django's console email backend, so messages appear in the terminal. Tests switch to Django's in-memory email backend. No paid service is required.

Run deadline alerts and retry failed emails manually:

```powershell
python manage.py send_alerts --dry-run     # list what would be sent
python manage.py send_alerts
python manage.py retry_failed_notifications
```

The deadline command uses the existing compliance engine and does not change deadline calculations. Per-user, per-channel delivery records prevent duplicate in-app and successful email deliveries. Failed email payloads are retained in the delivery ledger and can be retried with `retry_failed_notifications`; successful sends are not resent. The application does not configure a scheduler automatically. Follow [Windows Task Scheduler instructions](docs/WINDOWS_TASK_SCHEDULER.md) to configure unattended daily checks. Test manually first.

Optional SMTP environment values: `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`. Email sends use Django `EmailMessage.send()` with its default non-silent error handling; failed sends are recorded and retried by `retry_failed_notifications`. Use an approved app password/provider credential, not a normal account password.

## Roles and file security

- Tenant: submits reports and accesses their own reports, photos, PDFs and notifications.
- Housing Officer: manages cases and assigns contractors.
- Contractor: sees and updates only cases assigned to their account.
- Manager: uses compliance dashboards, rule configuration and reports.
- Administrator: Django administration requires Django staff/superuser access.

Photos are streamed through an authenticated, permission-checked endpoint. The public Django media route has been removed. Production web servers/storage must not expose `MEDIA_ROOT` directly. Image uploads are limited to 5 MB and 25 megapixels; Pillow checks the real content (only JPEG, PNG or WebP), then the image is re-saved to remove metadata such as GPS location and given a random file name (`repairs/image_safety.py`). PDF downloads are restricted to the owning tenant.

## Production preparation

Set a strong `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, and a specific comma-separated `DJANGO_ALLOWED_HOSTS`. Configure PostgreSQL and SMTP credentials through environment variables or a secret manager. Serve over HTTPS; secure cookies, SSL redirect and HSTS are enabled by default when DEBUG is false. Review reverse-proxy HTTPS settings before launch. Run `python manage.py check --deploy`, configure static collection and a production WSGI/ASGI server, back up PostgreSQL before migrations, keep media private, and configure/monitor a scheduler if automated alerts are needed. Do not use Django `runserver` in production.

## Project documentation

- [Requirements specification](docs/requirements/REQUIREMENTS.md): functional, non-functional and business rules
- [User stories with MoSCoW priorities](docs/requirements/USER_STORIES.md): 43 stories with acceptance criteria
- [UML use case diagram](docs/uml/README.md): diagram and traceability to the code
- [System design](docs/design/README.md): architecture diagram and ERD
- [Development history](docs/project/DEVELOPMENT_HISTORY.md): Git workflow, timeline and contributions
- [Product backlog](docs/project/backlog/BACKLOG.md): 43 stories with priority, owner and delivering commit

## Git branch and commits

See [`docs/member3/GitHub_Guide.md`](docs/member3/GitHub_Guide.md): branch `feature/member3-notifications-security`, stage patches and suggested commit messages ([`Development_Stages.md`](docs/member3/Development_Stages.md)), and a pull request description. Do not force-push over another member's work.

## Limitations

Windows Task Scheduler is documented, not configured by this code. SMTP is optional. The ZIP has no Git history, so commits/individual contributions must be created in the team's actual repository. Production hosting, HTTPS termination, private storage and database backups require deployment configuration.
