# Project Audit (Stage 1)

Prepared 27 November 2026, with AI assistance (see `AI_Assistance_Disclosure.md`).
Everything below comes from reading the source files. Nothing was run with
Django, because Django is not installed in the environment the audit was done in.

## 1. What was compared

| Input | What it is |
|---|---|
| `Housing_Tracker_Latest_27_Nov_2026.zip` | The combined project before the final Member 3 work (Members 1 and 2) |
| `Repair_Compliance_Tracker_Member3_Final.zip` | The same project with earlier Member 3 work added |
| `L5-Software_Engineering_-_Assessment-Brief_2026-27-1.pdf` | Coursework brief (CMS22202), deadline 11 Dec 2026, 4pm |

The GitHub repository and the `ashik-compliance` branch could **not** be
inspected, because no GitHub access was available. Before merging, compare that
branch with `main` yourself (see `GitHub_Guide.md`).

## 2. Which version is the correct integration base?

**The Member 3 ZIP.** Every file in the Latest ZIP is also in the Member 3 ZIP.
For each of the 18 files that differ, each difference was checked by hand:

| File | Latest ZIP | Member 3 ZIP | Kept |
|---|---|---|---|
| `config/settings.py` | Hard-coded `SECRET_KEY`, `DEBUG = True`, `ALLOWED_HOSTS = []`, a `MAILERS` setting | All values from environment variables / `.env`; production checks; secure cookies | Member 3 |
| `config/urls.py` | Serves `/media/` publicly | Public media route removed; photos go through a permission-checked view | Member 3 |
| `repairs/admin.py` | Thumbnail links to the public `/media/` URL | Thumbnail links to the protected view | Member 3 |
| `repairs/views.py` | Profile saves any email text | Email validated; photo view added; 403/404 handlers | Member 3 |
| `.github/workflows/ci.yml` | Only `DB_PASSWORD` set | All DB and Django variables set | Member 3 |
| `requirements.txt` | Saved as **UTF-16** (what PowerShell's `pip freeze > requirements.txt` produces), which `pip install -r` on the Linux CI runner may not read | Same packages, saved as plain ASCII | Member 3 |
| `.gitignore` | Basic | Also ignores `.env`, logs, `staticfiles/` | Member 3 |
| models, forms, notifications, signals, templates | Earlier versions | Later versions with the same features plus more | Member 3 |

Nothing from Members 1 and 2 was lost. The deadline engine (`deadlines.py`,
`compliance.py`, `workflow.py`) and migrations 0001–0007 are **identical** in
both ZIPs.

Two teammate features are **not in either ZIP**: bank holiday handling
changes on a teammate branch (migration 0005 already has bank holidays) and
the "Create an account" registration page. They must be merged from their
branches. Merge Member 3's pull request first, then they update from `main`.

## 3. Project overview

* **Apps:** one Django app, `repairs`, inside the project `config`.
* **Stack:** Django 6.1.3, PostgreSQL (psycopg 3), Pillow, ReportLab, pytest-django.
* **Models and relationships:**
  * `Report` (tenant → `User`, description, severity, photo) — one-to-one with `Case`
  * `Case` (status, deadlines, rule used, contractor → `User`, rating/feedback)
  * `AuditLog` (case, user, action, time) — written on every change
  * `RuleSet` / `DeadlineRule` (England and Scotland rules), `BankHoliday`, `DeadlineHistory`
  * `Notification` (user, case, message, read flag) and `Profile` (contact details, alert preferences)
  * `AlertDelivery`, `NotificationDelivery` (Member 3: stops duplicates, stores failed emails for retry)
* **Authentication and permissions:** Django login (`/accounts/login/`), `@login_required`
  on every private view, Django **groups** for roles (Tenant, Housing Officer,
  Contractor, Manager), Django staff/superuser for admin. Role checks are in each view
  (`user_in_groups`), and status rules are in `workflow.py`.
* **Workflow:** `reported → assigned → in_progress → completed` (reassignment allowed
  until completed). Only staff assign. Only the assigned contractor starts or completes.
* **Deadlines and alerts (Member 2):** `compliance.assign_deadline()` sets a deadline from
  the active rule set (hours or working days, bank holidays per region);
  `compliance.case_state()` returns on_track / at_risk / overdue / met / missed.
* **Notifications (Member 3, before this stage):** in-app notification model, unread count
  in the menu, emails via Django's email framework, preference checks, duplicate-prevention
  ledger, retry command, `send_alerts` command for at-risk/overdue cases.
* **Photo uploads:** optional photo on a report; size, extension and Pillow checks; served
  through `report_photo` with role checks.
* **Configuration:** `.env` loaded by a small built-in loader; `.env.example` has placeholders.
* **Tests:** `tests.py` (15), `test_compliance.py` (45), `test_deadlines.py` (30) by
  Members 1/2; `test_member3.py` (31). Total 121 before this stage.
* **CI:** GitHub Actions with a PostgreSQL 17 service: `check`, `makemigrations --check`,
  `migrate`, `pytest`.

## 4. Problems found

| # | Problem | Severity | Fixed in |
|---|---|---|---|
| 1 | **Every in-app notification would crash.** `notify_user()` never created the in-app `NotificationDelivery` row, but `_send_app()` then did `.get()` on it → `DoesNotExist`. Submitting a report would show a server error after saving the report. This shows the earlier Member 3 code had never been run. | High | Stage 1 |
| 2 | Opening the notifications page marked everything as read (a GET request changing data), and there was no way to mark one item read | Medium | Stage 2 |
| 3 | Notifications had no title and no link to their case | Requirement gap | Stages 1–2 |
| 4 | A notification error inside a status change could roll back the status change; an error after saving a report showed the tenant an error page | Medium | Stage 3 |
| 5 | `send_alerts` stopped at the first failing case; no dry-run option | Low | Stage 3 |
| 6 | Tenant feedback view accepted any HTTP method | Low | Stage 4 |
| 7 | Inactive contractor accounts could still be chosen when assigning | Low | Stage 4 |
| 8 | Uploaded photos kept the user's file name and the phone's **GPS location** (EXIF metadata) | Medium (privacy) | Stage 5 |
| 9 | Huge-dimension images were not limited ("decompression bomb") | Low | Stage 5 |
| 10 | No `STATIC_ROOT`, `CSRF_TRUSTED_ORIGINS`, proxy HTTPS setting or logging config for deployment | Low | Stage 6 |
| 11 | The old hard-coded secret key is in the Git history of `main` | Medium | Not code: **generate a new key** (see `Setup_Guide.md`) |
| 12 | Migrations 0008–0010 and `test_member3.py` were never run anywhere | Unknown | Run `tools/verify_member3.ps1` |

## 5. Development plan that was followed

1. Notification model and services (title, link helper, crash fix)
2. Notification pages wired into the workflow (history, unread filter, mark read, open case)
3. Email and reminders (safe failure handling, email link, `send_alerts --dry-run`)
4. Permissions (POST-only feedback, active contractors only)
5. Secure photos (`image_safety.py`: real-content check, re-encode, random names)
6. Configuration (static root, CSRF origins, proxy, logging, CI deploy check)
7. Integration and security tests (`test_member3_integration.py`, 39 tests)
8. Documentation (this folder)

## Appendix: original structure (Member 3 ZIP, before any change)

```
    .env.example
    .github/workflows/ci.yml
    .gitignore
    README.md
    config/__init__.py
    config/asgi.py
    config/settings.py
    config/urls.py
    config/wsgi.py
    docs/FINAL_MEMBER3_CHANGELOG.md
    docs/MANUAL_TEST_CHECKLIST.md
    docs/MEMBER3_IMPLEMENTATION_REPORT.md
    docs/SECURITY_NOTIFICATIONS.md
    docs/WINDOWS_TASK_SCHEDULER.md
    docs/compliance/AI_ASSISTANCE.md
    docs/compliance/README.md
    docs/compliance/TESTING.md
    manage.py
    pytest.ini
    repairs/__init__.py
    repairs/admin.py
    repairs/apps.py
    repairs/compliance.py
    repairs/context_processors.py
    repairs/deadlines.py
    repairs/forms.py
    repairs/management/__init__.py
    repairs/management/commands/__init__.py
    repairs/management/commands/import_bank_holidays.py
    repairs/management/commands/retry_failed_notifications.py
    repairs/management/commands/send_alerts.py
    repairs/migrations/0001_initial.py
    repairs/migrations/0002_ruleset_deadlinerule.py
    repairs/migrations/0003_notification.py
    repairs/migrations/0004_case_feedback_case_rating_profile.py
    repairs/migrations/0005_deadlines_and_bank_holidays.py
    repairs/migrations/0006_england_scotland_rule_sets.py
    repairs/migrations/0007_case_completed_at.py
    repairs/migrations/0008_alertdelivery.py
    repairs/migrations/0009_notificationdelivery.py
    repairs/migrations/0010_notificationdelivery_email_payload.py
    repairs/migrations/__init__.py
    repairs/models.py
    repairs/notifications.py
    repairs/pdf.py
    repairs/security.py
    repairs/signals.py
    repairs/templates/403.html
    repairs/templates/404.html
    repairs/templates/admin/base_site.html
    repairs/templates/admin/nav_sidebar.html
    repairs/templates/admin/repair_index.html
    repairs/templates/base.html
    repairs/templates/case_assign.html
    repairs/templates/case_list.html
    repairs/templates/case_update.html
    repairs/templates/compliance_rules.html
    repairs/templates/dashboard.html
    repairs/templates/home.html
    repairs/templates/my_cases.html
    repairs/templates/my_reports.html
    repairs/templates/notifications.html
    repairs/templates/profile.html
    repairs/templates/registration/login.html
    repairs/templates/report_done.html
    repairs/templates/report_form.html
    repairs/templates/terms.html
    repairs/test_compliance.py
    repairs/test_deadlines.py
    repairs/test_member3.py
    repairs/tests.py
    repairs/utils.py
    repairs/views.py
    repairs/workflow.py
    requirements.txt
```
