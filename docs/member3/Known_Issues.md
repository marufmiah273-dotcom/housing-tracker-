# Known Issues and Limitations

## Not yet verified (most important)

1. **No Django code from Member 3 has been run yet.** That covers this stage
   and the earlier Member 3 work (`test_member3.py`, migrations 0008–0010). One
   crash bug was found by reading the code and fixed (see `Project_Audit.md`
   #1), which shows that more problems are possible. Run `tools/verify_member3.ps1`
   and fix any failures before submitting.
2. The new migration `0011_notification_title.py` was written by hand.
   `makemigrations --check` will confirm it matches the model.
3. Pages have not been viewed in a browser after these changes (light or dark mode, mobile width).
4. Real SMTP email delivery has not been tested.
5. The GitHub repository and the `ashik-compliance` branch were not inspected.

## Warnings

* The email configuration uses `MAILERS`. The combined branch passed 181 tests and 22 subtests with no deprecation warnings. External SMTP delivery remains unverified.

## Functional limitations

* Automatic reminders and failed-email retries require scheduled runs of `send_alerts` and `retry_failed_notifications`. No matching Windows Task Scheduler tasks were found on the development PC, so unattended execution remains unverified there.
* Email sending holds the notification delivery row lock until the result is recorded. The SMTP backend has a 10-second timeout for individual blocking operations.
* Notification links send each role to the most relevant existing page. There is no separate "case detail" page for tenants; they go to their report's section on My reports.
* At-risk and overdue alerts go to every officer and manager, not just one assigned officer (the project has no "case owner" officer field).
* The notifications page shows times as "x hours ago" (exact time on hover).

## Security limitations

* No login rate limiting or account lockout (e.g. `django-axes` could add this).
* No two-factor authentication.
* Uploaded photos are not virus-scanned. They are re-encoded, which removes non-image content, but a scanning service is advised for production.
* Django admin access for staff depends on the model permissions given to each group.
* The privacy notice link in `terms.html` is a placeholder.
* The old secret key exists in Git history. It must never be used on a real server.

## Teammate work not included

* "Create an account" registration (teammate branch).
* Any bank-holiday changes on teammate branches beyond migration 0005.

Merge those after this branch, then rerun all tests.

## Code style notes (pre-existing, left unchanged)

`ruff` reports unused imports in `test_member3.py` and minor style notes in
`test_compliance.py` and `import_bank_holidays.py`. They don't affect behaviour.
They were left alone so other members' files aren't changed unnecessarily.
