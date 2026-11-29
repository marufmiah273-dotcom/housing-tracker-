# Member 3: Security and Notifications

## Security controls

- Existing role checks remain in place. Tenant case/PDF queries are ownership-scoped; contractor case queries are filtered to the logged-in contractor.
- Photos are delivered through an authenticated route permitting the owning tenant, assigned contractor, authorised housing/manager staff, or Django staff. Public media serving has been removed.
- Uploads accept JPG/JPEG, PNG and WebP, are limited to 5 MB, and are verified by Pillow.
- PDF downloads remain tenant-owner scoped and return private/no-store headers.
- Django admin requires `is_staff`; application group membership alone does not grant admin access. CSRF middleware remains enabled.

## Notification behaviour

Report submission alerts the tenant and staff. Assignment alerts the tenant and selected contractor. In-progress/completed changes alert the tenant and relevant housing staff. At-risk/overdue alerts go to tenant, assigned contractor (if present), housing officers and managers. App/email preferences are evaluated independently. The test process uses Django’s in-memory email backend; local development uses the console backend.

`AlertDelivery` uses a unique case + alert-type constraint to prevent repeated at-risk or overdue dispatches when the management command runs repeatedly.

## Scheduling

`python manage.py send_alerts` runs once. Windows Task Scheduler is a separate operator configuration; the repository does not claim that scheduling is already active.

## Tests added

`repairs/test_member3.py` covers photo access, tenant isolation, contractor ownership, preferences, duplicate alerts, PDF isolation, admin access, upload validation and notification list isolation. Run using `python manage.py test` or `python -m pytest -q`.
