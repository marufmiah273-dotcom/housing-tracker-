# My Contribution as Member 3 (beginner-friendly explanation)

**Project:** Repair Compliance Tracker (Housing Repair and Compliance Management System)
**Member 3 role:** notifications, email, security and role-based access, secure
photo uploads, secure configuration, integration and security testing,
documentation, deployment preparation.

> **Honesty note.** Much of this code was drafted with an AI assistant. See
> `AI_Assistance_Disclosure.md`. Before you submit or present it, read each file
> named below, run the tests yourself, and make sure you can explain it in your
> own words. Section 9 lists the parts to study first.

---

## How my part connects to Members 1 and 2

```
Tenant submits report ──► Member 1: Report + Case saved
                              │
                              ▼
                     Member 2: compliance.assign_deadline()  (England/Scotland rules,
                              │                               working days, bank holidays)
                              ▼
          ┌──────── Member 3: notify_report_submitted() ──► tenant + staff
          │                                                  (in-app + email)
Officer assigns ─► Member 2: workflow.change_status() ─► AuditLog row
                              │
                              ▼
                     Member 3: signals.py sees "Status changed to ..." ─► notify_status_changed()
                              │
Every hour ─► Member 3: send_alerts ─► Member 2: compliance.case_state() ─► at risk / overdue alerts
```

I did **not** change how deadlines are calculated or which status changes are
allowed. My code *reads* Member 2's results and *reacts* to Member 1's and
Member 2's events.

---

## 1. In-app notifications

**What it does.** Every user has a Notifications page. Each item shows a title
(for example "Contractor assigned"), a message, how long ago it arrived, and
whether it is new. A red counter in the menu shows how many are unread. Users
can mark one item read, mark all read, show only unread items, page through
older ones, and click **View case** to jump to the right page for their role.

**Why it is needed.** Tenants, officers and contractors need to know when
something happens to a repair without checking every page. Housing law
deadlines (such as Awaab's Law) mean staff must see "at risk" and "overdue"
cases quickly.

**Files.**
* `repairs/models.py` — `Notification` (now with `title`) and `NotificationDelivery`
* `repairs/migrations/0011_notification_title.py` — adds the title column
* `repairs/notifications.py` — `notify_user()`, the event functions and `notification_link()`
* `repairs/views.py` — `notifications`, `notification_read`, `notification_open`, `notifications_read_all`
* `repairs/templates/notifications.html`, `base.html` (counter), `home.html` (recent update)
* `repairs/context_processors.py` — `notif_count`

**Events and who receives them**

| Event | Title | Recipients |
|---|---|---|
| New report | Report received / New repair report | Tenant / housing officers and managers |
| Contractor assigned | Contractor assigned | Tenant and the assigned contractor |
| Work started | Status updated | Tenant, officers, managers |
| Work completed | Repair completed | Tenant, officers, managers |
| Deadline close | Deadline approaching | Officers, managers, tenant, contractor |
| Deadline passed | Repair overdue | Officers, managers, tenant, contractor |

**How duplicates are prevented.** Each event has an *event key* (for example
`case:12:deadline-alert:overdue`). `NotificationDelivery` has a database rule
(`UniqueConstraint`) saying each user gets each event key once per channel
(in-app, email). Running `send_alerts` ten times still gives one alert.

**How it is kept private.** Every query filters by `user=request.user`. Opening
or marking someone else's notification returns **404 Not Found**, so you can't
even tell whether that id exists. "Mark as read" uses POST with a CSRF token,
because it changes data.

**Test it.** `test_member3_integration.py` → `NotificationFeatureTests`.
**Demonstrate it.** See `Demonstration_Guide.md`, steps 2–5.

---

## 2. Email notifications

**What it does.** The same events also send an email, if the user has an email
address and has **Email updates** switched on in My profile. Each email ends
with a link to the Notifications page (`SITE_URL`).

**Why it is needed.** Contractors and tenants are not always logged in.

**Files.** `repairs/notifications.py` (`_send_email`, `retry_failed_email_deliveries`),
`repairs/management/commands/retry_failed_notifications.py`, `config/settings.py`
(email settings), `.env.example`.

**Safe by default.** Development uses Django's **console** backend: emails are
printed in the terminal and nothing is really sent. Tests use the **locmem**
(in-memory) backend. No password is needed to try it.

**What happens when email fails.** The error is caught and logged. The delivery is marked
`failed` and the subject and body are stored. The report or status change still
succeeds. `python manage.py retry_failed_notifications` sends failed ones again
and never re-sends one that worked.

**Test it.** `EmailSafetyTests`, plus the retry tests in `test_member3.py`.
**Not verified:** real delivery through an SMTP provider has **not** been tested.

---

## 3. Scheduled reminders (approaching and overdue deadlines)

**What it does.** `python manage.py send_alerts` looks at every open case and
asks Member 2's `compliance.case_state()` whether it is at risk or overdue. If
it is, it notifies the right people (once). `--dry-run` shows what would happen
without sending.

**Why this design (and not Celery).** The project has no background-task system.
Celery would need Redis or RabbitMQ and an extra worker process, which is a lot
for a student project on Windows. A Django management command plus **Windows
Task Scheduler** running it **every hour** does the job with nothing new to install.

**Files.** `repairs/management/commands/send_alerts.py`, `docs/WINDOWS_TASK_SCHEDULER.md`.

**Test it.** `DeadlineReminderTests` (overdue, approaching, on-track, completed, dry run).

---

## 4. Security and role-based access control

**What it does.** Every private page requires login, and every view checks the
user's role **on the server** before doing anything:

| Role | Can | Cannot |
|---|---|---|
| Tenant | Report, see own reports/PDF/photos, rate own completed repair | See others' reports, staff or contractor pages |
| Contractor | See and update **only assigned** cases | Assign, see other cases, submit tenant reports |
| Housing Officer | See all cases, assign contractors | Dashboard, CSV export, change rule sets |
| Manager | Everything an officer can + dashboard, CSV, rule sets | — |
| Admin | Django admin (staff/superuser) | — |

**Main protections.**
* *Insecure direct object references (IDOR):* changing the number in a URL
  doesn't help. Lookups include the owner, for example
  `get_object_or_404(Case, id=case_id, contractor=request.user)`.
* *CSRF:* Django's `CsrfViewMiddleware` is on, and every form has `{% csrf_token %}`.
  Data-changing views use `@require_POST`.
* *Form tampering:* the contractor dropdown only accepts **active** users in the
  Contractor group, checked on the server.
* *XSS:* Django templates escape output automatically; no `|safe` on user data.
* *CSV injection:* Member 2's `safe_csv_value()` neutralises cells starting with `=`, `+`, `-`, `@`.

**Files.** `repairs/views.py`, `repairs/workflow.py` (Member 2's rules), `repairs/forms.py`.
**Test it.** `AccessControlTests` and the tests in `test_member3.py`.

---

## 5. Secure photo uploads

**What it does.** When a tenant attaches a photo, `repairs/image_safety.py`:
1. refuses anything over **5 MB**;
2. reads the **real content** with Pillow, ignoring the file name and the browser's type (both can be faked);
3. accepts only real **JPEG, PNG, WebP**, so it rejects GIF, SVG, HTML, PHP and EXE files even if they are renamed `.jpg`;
4. refuses images over **25 million pixels** (a "decompression bomb" can crash a server);
5. **re-saves the image as a new file**, which removes hidden metadata such as the **GPS location** phones add, and anything appended to the file;
6. gives it a **random name** like `3f9c…e1.png`, so the user's own file name is never stored.

Photos are never public. `report_photo` streams them only to the tenant who
reported, the assigned contractor, officers, managers and admins. It also sends
`X-Content-Type-Options: nosniff` and a `sandbox` Content-Security-Policy, and is
never cached.

**Files.** `repairs/image_safety.py` (new), `repairs/forms.py` (`clean_photo`), `repairs/views.py` (`report_photo`).
**Test it.** `SecurePhotoTests`, plus the standalone photo checks in `Testing_Report.md`, section 2.

---

## 6. Secure configuration

**What it does.** No secret is written in the code. `config/settings.py` reads
everything from environment variables, or from a private `.env` file that Git
ignores. If `DEBUG` is off, the app **refuses to start** with a weak or
placeholder secret key or with `ALLOWED_HOSTS=*` (`repairs/security.py`). It
also turns on secure cookies, HTTPS redirect and HSTS.

**Added at this stage.** `STATIC_ROOT`, `DJANGO_CSRF_TRUSTED_ORIGINS`,
`DJANGO_BEHIND_HTTPS_PROXY`, referrer policy, logging of failures to the
terminal, `SITE_URL`, and a CI step that runs `manage.py check --deploy` with
production-style settings.

---

## 7. Testing

I added `repairs/test_member3_integration.py` with **39 tests**: notifications,
ownership, read/unread, email failure, duplicate prevention, deadline reminders,
roles, CSRF, photo validation, photo access, and one full repair from report to
feedback through the real pages. Together with the existing files there are
**160 test methods**. **They have not been run yet.** See `Testing_Report.md`.

## 8. Documentation and deployment preparation

This folder, the updated `README.md`, `docs/WINDOWS_TASK_SCHEDULER.md`, and
`tools/verify_member3.ps1`. The project is **not deployed**. `Deployment_Guide.md`
explains what a deployment would need.

---

## 9. The code to understand first (with explanations)

### 9.1 `notify_user()` in `repairs/notifications.py`

```python
key = _event_key(case, message, email_subject, email_body, event_key)  # a fingerprint of the event
if wants_app(user):                       # user has "App alerts" on
    _delivery(user, key, 'app')           # make sure a ledger row exists (bug fix)
    app_created = _send_app(user, case, message, key, title)
if email_subject and wants_email(user):   # user has an email address and "Email updates" on
    body = (email_body or message) + _email_footer()
    _delivery(user, key, 'email', {...})  # store subject/body so a failed email can be retried
    _send_email(user, key, email_subject, body)
```
`_send_app` locks the ledger row (`select_for_update`). If it's already `sent`,
it does nothing. That's how duplicates are prevented, even if two requests
arrive at the same moment.

### 9.2 Ownership check in `repairs/views.py`

```python
def _own_notification(request, notification_id):
    return get_object_or_404(Notification..., pk=notification_id, user=request.user)
```
Because `user=request.user` is part of the lookup, another user's id simply isn't found.

### 9.3 `clean_image()` in `repairs/image_safety.py`

```python
with Image.open(fileobj) as probe:        # Pillow reads the real bytes
    image_format = probe.format           # "JPEG", "PNG", "GIF", ...
    probe.verify()                        # is the file structure valid?
if image_format not in ALLOWED_FORMATS:   # only JPEG/PNG/WEBP
    raise UnsafeImage(...)
...
image.info = {}                           # drop metadata (GPS, comments)
image.save(output, format=image_format, exif=b'')   # brand-new clean file
new_name = f'{uuid.uuid4().hex}.{extension}'         # random file name
```

### 9.4 Why a broken notification can't break a repair (`repairs/signals.py`)

```python
try:
    notify_status_changed(instance.case, status, event_key=f'audit-log:{instance.pk}')
except Exception:
    logger.exception(...)    # record the problem, but let the status change finish
```

---

## 10. Questions my lecturer might ask, and how to answer

| Question | How to answer (from the actual code) |
|---|---|
| How do you stop a tenant seeing another tenant's case? | Each view filters by the owner, e.g. `report__tenant=request.user`, so another tenant's id gives 404. Tested in `AccessControlTests`. |
| Where are permissions enforced — in the template or on the server? | On the server. Templates only *hide* links (`nav_tenant` etc.); the views raise `PermissionDenied` or 404 even if someone types the URL. |
| Why does "Mark as read" use a form and not a link? | It changes data, so it must be POST with a CSRF token. A link (GET) could be triggered by another website or by a browser pre-loading links. |
| How do you stop duplicate notifications? | The `NotificationDelivery` table has a unique constraint on (user, event key, channel), and the row is locked while sending. |
| What happens if the email server is down? | `_send_email` catches the error, marks the delivery `failed` with the message stored, logs a warning, and the repair action still succeeds. `retry_failed_notifications` sends it later. |
| Why not Celery? | No task queue exists in the project. Celery would add Redis plus a worker. A management command plus Task Scheduler is simpler and enough for hourly checks. Celery would be the next step for a larger system. |
| How do you know a file is really an image? | Pillow reads the content; the extension and browser type are ignored. Then the image is re-saved, so only pixel data survives. |
| Why re-save the photo? | It removes GPS location and other personal metadata (privacy/GDPR), and any hidden content added to the file. |
| Where is the secret key? | In an environment variable or `.env`, never in Git. In production the app refuses to start with a weak key (`security.py`). |
| How did you test it? | 39 integration tests + 31 earlier Member 3 tests, run with pytest and GitHub Actions against PostgreSQL. (Only claim results you actually ran: see `Testing_Report.md`.) |
| How does your work use Member 2's? | `send_alerts` calls `compliance.case_state()`; notifications react to audit-log rows written by `workflow.change_status()`. Deadline logic was not changed. |
| What would you improve? | Login rate limiting, cloud private storage for photos, a proper task queue, real SMTP testing, accessibility audit. See `Known_Issues.md`. |
| How did you use AI? | Be honest and specific: see `AI_Assistance_Disclosure.md`. |

## 11. Final Member 3 changes on 2 December 2026

- In `repairs/notifications.py`, I formatted deadlines in assignment emails and overdue or at-risk alerts. Date-only deadlines now use a readable date. Alerts with a timestamp show London local time and the time-zone abbreviation. Missing deadlines display as `Not set`.
- I tested a Django `MAILERS` migration on my branch and verified that it cleared the seven email deprecation warnings. The final branch uses the `MAILERS` configuration already merged into `main`, which defaults to console email in development and SMTP in production.

On my branch, all 70 Member 3 tests passed, covering notification preferences, duplicate prevention, failed-email retries, and photo and role-based access. After merging the latest `main`, the full suite passed 181 tests and 22 subtests with no warnings reported. The Django system and migration consistency checks also passed. See `Testing_Report.md` for the results and sample deadline output.

External SMTP delivery and unattended Windows Task Scheduler execution remain unverified on my development PC.