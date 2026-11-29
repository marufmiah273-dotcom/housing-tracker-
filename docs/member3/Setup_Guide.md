# Setup Guide (Windows 10/11, VS Code, PowerShell, PostgreSQL)

Follow the steps in order. Commands go in the VS Code terminal
(**Terminal → New Terminal**, PowerShell).

## 1. Requirements

| Software | Version | Notes |
|---|---|---|
| Python | 3.13 (same as CI) | During install tick **Add python.exe to PATH** |
| PostgreSQL | 16 or 17 | Remember the password you set for the `postgres` user |
| Git | any recent | |
| VS Code | any recent | Python extension recommended |

Check them:

```powershell
python --version
psql --version
git --version
```

If `psql` isn't found, PostgreSQL's `bin` folder isn't on PATH. You can use
pgAdmin instead for step 4.

## 2. Get the code

If you already have the repository (`C:\Users\User\housing-tracker-`), see
`GitHub_Guide.md` for how to add this version on a new branch. Otherwise:

```powershell
cd C:\Users\User
git clone https://github.com/marufmiah273-dotcom/housing-tracker-.git
cd housing-tracker-
```

## 3. Virtual environment and packages

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If activation is blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.
`(.venv)` at the start of the prompt means it worked. (Your existing folder may
use `venv` instead of `.venv`; both are ignored by Git.)

## 4. Database

Create a **development** database (skip if it already exists; never drop an existing one):

```powershell
psql -U postgres -c "CREATE DATABASE housing_tracker;"
```

## 5. Environment file (`.env`)

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Open `.env` in VS Code and set:

```text
DJANGO_SECRET_KEY=<paste the long random text>
DB_PASSWORD=<your PostgreSQL password>
```

Leave everything else as it is for local development. `.env` is in
`.gitignore`. Check it never appears in `git status`.

> Don't reuse the old key that starts with `django-insecure-s5xv...`. It is in
> the repository's history, so it is public to anyone with access.

## 6. Migrate, check, create users

```powershell
python manage.py migrate
python manage.py check
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/admin/>, log in, and:

1. **Groups → Add**: create `Tenant`, `Housing Officer`, `Contractor`, `Manager` (exact spelling) if they don't exist.
2. **Users → Add**: create one user per role (e.g. `tenant1`, `officer1`, `contractor1`, `manager1`), give each an **email address**, and add them to their group.
3. **Rule sets**: make sure one rule set (England or Scotland) is active.

Then open <http://127.0.0.1:8000/> and log in as each user.

## 7. Notifications and email

* **In-app notifications** work straight away.
* **Emails** are printed in the terminal running `runserver` (console backend). Nothing is really sent.
* Users control both in **My profile** ("Email updates", "App alerts").
* To try real SMTP later, see `Deployment_Guide.md`, section 4.

## 8. Scheduled reminders

Try it by hand first:

```powershell
python manage.py send_alerts --dry-run
python manage.py send_alerts
python manage.py retry_failed_notifications
```

To run them automatically, follow `docs/WINDOWS_TASK_SCHEDULER.md`
(every hour for `send_alerts`).

## 9. Tests

```powershell
python -m pytest -q
```

Or run every check and save the output as evidence:

```powershell
.\tools\verify_member3.ps1
```

Tests create a temporary test database, so the PostgreSQL user needs
permission to create databases (the `postgres` user has it).

## 10. Common problems

| Message | Fix |
|---|---|
| `password authentication failed for user "postgres"` | `DB_PASSWORD` in `.env` is wrong |
| `database "housing_tracker" does not exist` | Do step 4 |
| `permission denied to create database` (tests) | Use the `postgres` user, or `ALTER USER <name> CREATEDB;` |
| `ImproperlyConfigured: Set a unique DJANGO_SECRET_KEY` | You set `DJANGO_DEBUG=False`; set a real key or set DEBUG back to True locally |
| `No module named django` | Activate the virtual environment (step 3) |
| Page shows 403 | Correct behaviour if that role isn't allowed; check the user's group |
