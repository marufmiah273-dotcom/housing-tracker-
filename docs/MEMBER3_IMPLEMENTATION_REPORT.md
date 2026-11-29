# Member 3 implementation report — Repair Compliance Tracker

## Scope and preservation

This contribution extends the supplied Django project. It does not replace the application or rewrite Member 1's reporting/authentication/frontend work or Member 2's deadline calculations, England/Scotland rule sets, compliance dashboard, CSV export or deadline tests. The original `repairs/deadlines.py`, `repairs/compliance.py`, `repairs/workflow.py`, and existing test modules were left unchanged.

## Implemented changes

### Access control and file privacy

- Existing view-level role checks for Housing Officer, Manager and Contractor remain in place.
- Tenant report submission and report-list pages now require the Tenant role, while legacy accounts with no group retain the previous tenant-like behaviour for compatibility. Explicitly assigned non-tenant roles cannot submit tenant reports.
- Contractor case queries and updates remain scoped to `contractor=request.user`; attempts to guess another case ID return 404.
- Tenant PDFs remain scoped to `report__tenant=request.user`, and now include private/no-store and nosniff response headers.
- The public development media route was removed. A new authenticated photo endpoint allows only the report owner, assigned contractor, Housing Officer/Manager, or Django staff. It returns 403 for logged-in users without permission and does not expose storage paths.
- Uploads accept JPG/JPEG, PNG and WebP, enforce a 5 MB limit, check the content type when present, and verify the actual image with Pillow.
- Django admin continues to use Django's built-in `is_staff` access requirement. Application group membership alone does not grant admin access.
- CSRF middleware was preserved. Profile email updates now receive server-side email validation.

### Notifications and alerts

- Reworked notification helpers to respect `Profile.app_alerts` and `Profile.email_updates` independently.
- New reports notify the tenant and relevant staff; assignment notifies the tenant and selected contractor; start/completion status changes notify the tenant and relevant housing staff.
- At-risk and overdue alerts are sent to tenants, assigned contractors where present, Housing Officers and Managers.
- Added `AlertDelivery` and migration `0008_alertdelivery.py`, with a unique `(case, alert_type)` constraint. Repeated command runs therefore do not repeat the same at-risk or overdue alert type. At-risk and overdue are separate event types.
- Repaired `send_alerts.py` to use the existing `compliance.case_state()` engine rather than the old date-only helper. The command executes once when invoked; no scheduler is installed automatically.
- Django's standard `EMAIL_BACKEND` is now configured. Local development defaults to the console backend. Optional SMTP settings are read from environment variables.

### Configuration and user experience

- Replaced the hardcoded Django secret with `DJANGO_SECRET_KEY`; production mode refuses to start with the development placeholder.
- Added `.env` loading using Python's standard library, `.env.example`, and `.gitignore` protection for real environment files.
- Database configuration remains PostgreSQL and continues to use `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT`.
- Added environment-driven `DEBUG`, `ALLOWED_HOSTS`, secure cookie, HTTPS redirect, HSTS and content-type security settings.
- Added styled 403 and 404 templates.
- Added admin changelist row colour overrides to preserve text contrast in light and dark themes.
- Re-encoded `requirements.txt` from UTF-16 to UTF-8; package pins were preserved.
- Added Windows/VS Code setup, testing, alert scheduling, deployment and Git branch guidance in `README.md`.

## Files changed

### Modified

- `.github/workflows/ci.yml`
- `.gitignore`
- `config/settings.py`
- `config/urls.py`
- `repairs/admin.py`
- `repairs/forms.py`
- `repairs/models.py`
- `repairs/notifications.py`
- `repairs/signals.py`
- `repairs/management/commands/send_alerts.py`
- `repairs/templates/admin/base_site.html`
- `repairs/templates/my_reports.html`
- `repairs/templates/profile.html`
- `repairs/views.py`
- `requirements.txt`

### Added

- `.env.example`
- `README.md`
- `docs/SECURITY_NOTIFICATIONS.md`
- `docs/MEMBER3_IMPLEMENTATION_REPORT.md`
- `repairs/migrations/0008_alertdelivery.py`
- `repairs/templates/403.html`
- `repairs/templates/404.html`
- `repairs/test_member3.py`

## Test status

- Python AST parsing: passed for all 37 Python source files.
- Python bytecode compilation (`python -m compileall -q config repairs`): passed.
- Original test methods: 90 retained across the original test modules; no original test module was edited or removed.
- New Member 3 test methods: 18 added in `repairs/test_member3.py`.
- Total discovered test methods by source count: 108.
- `python manage.py check`: not executed successfully because Django is not installed in the isolated editing environment (`ModuleNotFoundError: No module named 'django'`).
- `python manage.py migrate --check`: not executed for the same reason.
- `python -m pytest -q`: collection blocked because Django and pytest-django are unavailable in the isolated editing environment.
- Dependency installation was attempted with `pip install -r requirements.txt`, but network/DNS access to the package index was unavailable. No claim is made that Django checks, migrations or application tests passed.

## Remaining verification required on the developer's Windows machine or CI

1. Create/activate the project's Python virtual environment and install `requirements.txt`.
2. Configure PostgreSQL and `.env` without changing or deleting the existing database.
3. Run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py migrate`, `python manage.py test`, and `python -m pytest -q`.
4. Verify image access as owner, another tenant, assigned contractor, unassigned contractor, officer and manager.
5. Verify both notification preferences separately and inspect console email output.
6. Run `python manage.py send_alerts` twice against test cases and confirm the second run does not repeat the same event type.
7. Run the CI workflow on the feature branch before creating the pull request.

## Known limitations

- The ZIP contains no `.git` directory or remote history. No branch, commit or pull request has been created. The README provides commands to create the branch in the team's real repository.
- Windows Task Scheduler is documented but not configured by the application.
- SMTP delivery is optional and requires the deployer to configure a valid provider credential.
- Production HTTPS termination, private persistent media storage, PostgreSQL backups and the WSGI/ASGI hosting process must be configured by the deployment operator.
- The current alert dispatch ledger records one at-risk and one overdue event per case lifetime. If the team later needs re-alerting after a deadline is formally revised, the event key should be extended to include a deadline revision/version.
