# Changed Files (this final Member 3 stage)

Compared with the earlier Member 3 ZIP (`Repair_Compliance_Tracker_Member3_Final.zip`).
Files from Members 1 and 2 that are **not** listed here were not changed:
`deadlines.py`, `compliance.py`, `workflow.py`, `utils.py`, `pdf.py`,
`tests.py`, `test_compliance.py`, `test_deadlines.py`, `test_member3.py`,
migrations 0001–0010, and all templates not listed.

## New files

| File | Purpose |
|---|---|
| `repairs/image_safety.py` | Photo checks: real format, size, pixel limit, metadata removal, random name |
| `repairs/migrations/0011_notification_title.py` | Adds `Notification.title` (blank for existing rows) |
| `repairs/test_member3_integration.py` | 39 integration and security tests |
| `tools/verify_member3.ps1` | Runs all checks on Windows and saves real output as evidence |
| `tools/check_image_safety.py` | 22 standalone photo checks (Pillow only) |
| `docs/member3/*.md` | This documentation set |

## Modified files

| File | Change | Owner of original code |
|---|---|---|
| `repairs/models.py` | `Notification.title` field and `heading` property | Member 1 model, Member 3 field |
| `repairs/notifications.py` | **Crash fix** (in-app ledger row created before locking); titles for each event; email link footer; `notification_link()` | Member 3 |
| `repairs/views.py` | Notification history with pagination and unread filter; mark one/all read; open case; notification errors no longer break report/assign; `case_feedback` POST-only; photo response headers | Members 1–3 |
| `repairs/forms.py` | `clean_photo` uses `image_safety`; contractor dropdown limited to active accounts | Member 1, Member 3 |
| `repairs/signals.py` | Notification errors are logged instead of undoing a status change; assignment notifications are now sent from the workflow's audit row (fix after the first test run) | Member 3 |
| `repairs/management/commands/send_alerts.py` | `--dry-run`; one failing case doesn't stop the rest; comments on Member 2's engine | Member 3 |
| `repairs/templates/notifications.html` | Titles, View case, Mark as read, Mark all as read, All/Unread, pages | Member 3 |
| `repairs/templates/base.html` | Unread badge shows "99+" and has an accessible label (one line) | Member 1 |
| `repairs/templates/home.html` | Recent update shows its title and links to notifications (one line) | Member 1 |
| `repairs/templates/my_reports.html` | Each report section has `id="case-N"` so links can jump to it (one attribute) | Member 1 |
| `config/urls.py` | Three notification URLs | Member 1 |
| `config/settings.py` | `SITE_URL`, `STATIC_ROOT`, referrer policy, SameSite cookies, `CSRF_TRUSTED_ORIGINS`, optional proxy HTTPS header, logging | All |
| `.env.example` | `SITE_URL` and commented deployment variables (placeholders only) | Member 3 |
| `.gitignore` | Also ignores `.venv/` | All |
| `.github/workflows/ci.yml` | pip cache; production-settings `check --deploy` step | All |
| `docs/WINDOWS_TASK_SCHEDULER.md` | Recommends hourly `send_alerts` | Member 3 |
| `README.md` | Points to the new docs, test commands and notification features | All |

## Not changed on purpose

* Deadline calculation, rule sets, bank holidays, workflow transitions (Member 2)
* Role names and who may do what
* Visual design: the new page elements reuse the existing CSS variables, `.btn`, `.panel` and dark-mode colours
* `requirements.txt`: **no new dependencies**
