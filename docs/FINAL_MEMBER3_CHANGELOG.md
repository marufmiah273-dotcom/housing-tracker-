# Member 3 final regression update

## Scope

This update is layered onto the existing Member 3 project. It does not replace the Django project, reset the database, or alter deadline calculations, England/Scotland rules, workflow transitions, compliance dashboards, CSV exports, or the three original test modules.

## Changes

- Tenant-only navigation and home-page actions are rendered only for the Tenant role (plus legacy ungrouped, non-staff accounts retained for backward compatibility). Contractor, Housing Officer, Manager and Django staff/admin accounts do not see tenant report links.
- Added `NotificationDelivery`, keyed by user, event and channel, with a database uniqueness constraint. In-app and email deliveries now have independent idempotency records.
- Existing identical in-app notifications are adopted into the delivery ledger after upgrade, avoiding a duplicate in-app alert for a previously recorded event.
- Email uses `EmailMessage.send()` without passing the deprecated `fail_silently` option. The default is non-silent. Exceptions are recorded with the original email subject/body and can be retried with the `retry_failed_notifications` management command. A successful email is not sent again.
- Email delivery holds a row lock until its outcome is committed. This serialises concurrent sends for the same recipient/event and ensures an interrupted database transaction leaves the delivery retryable.
- Report submission and contractor assignment notifications remain explicitly dispatched by their views. The audit-log signal now dispatches status-change notifications only, removing duplicate report/assignment dispatch paths. Status notification event keys use the audit-log row ID.
- Production secret keys must be unique-looking, at least 50 characters and not a known placeholder. Production `ALLOWED_HOSTS` must contain explicit hostnames and cannot be empty or `*`.
- Added Windows Task Scheduler setup and verification instructions for both deadline alerts and failed-email retries.
- Added regression tests for role navigation, notification idempotency, retryable failed email, preference handling, legacy in-app notification adoption and production configuration validation.

## Database

New migrations: `repairs/migrations/0009_notificationdelivery.py` and `repairs/migrations/0010_notificationdelivery_email_payload.py`.

They create the per-user, per-event, per-channel delivery ledger, its uniqueness constraint/index, and stored email subject/body for retry. Apply with `python manage.py migrate`. This migration does not delete or reset existing application data.

## Test status

The original `repairs/tests.py`, `repairs/test_compliance.py` and `repairs/test_deadlines.py` files are byte-for-byte unchanged. They contain 90 test methods in total (15 + 45 + 30).

`repairs/test_member3.py` now contains 31 test methods, including 13 final regression tests added in this update. Total discovered test methods by source count: 121.

In the artifact preparation environment, Django is not installed (`ModuleNotFoundError: No module named 'django'`). Therefore Django system checks, migrations, database-backed tests and the complete pytest suite were not executed here. Python syntax compilation and AST parsing were executed successfully. See the delivery summary supplied with the ZIP for the exact verification boundary.

## Integration notes

Run the migration and tests against a development/test PostgreSQL database, not production. Keep the `.env` file private. The Windows scheduled task is not installed by the application; a Windows administrator must create it using `docs/WINDOWS_TASK_SCHEDULER.md`.
