# Testing Report: Advanced Compliance and Deadline Management

This report separates what was **actually executed** from what was **written but
not executed**. Nothing below is an estimated or invented result.

## 1. Environment used during development

* The code was developed with AI assistance in a sandbox: Linux, Python 3.13.18,
  pytest 9.1.1, PostgreSQL client 16.
* **Django, psycopg and pytest-django were not installed, and the sandbox had
  no internet access to install them** (`pip install Django==6.1.3` failed with
  a name-resolution error). So **no Django test, migration, `manage.py check`
  or page request could be run in that environment.**

## 2. Executed checks and actual results

| Check | Command / method | Actual result |
|---|---|---|
| Pure deadline unit tests | `python -m pytest repairs/test_deadlines.py` | **30 passed**, 1 warning (`Unknown config option: DJANGO_SETTINGS_MODULE`, because pytest-django was not installed) |
| Python syntax | `py_compile` on every `.py` file | All files compile |
| Unused imports | Small AST script | None in new or changed code (one pre-existing unused import, `Case` in `repairs/forms.py`, was left alone) |
| Template tags balanced | Script matching `if/for/block/with` and their `end` tags in every template | No mismatches |
| Seeded bank holidays | Script: no seeded holiday falls on a weekend, and Good Friday/Easter Monday match a computed Easter for 2025–2027 | Passed |
| Dashboard and rules page layout | Templates converted to Jinja2 and rendered with sample data, then screenshotted in headless Chrome at 1400px and 390px, light and dark mode | Layout checked visually; filter-row and tile-width issues found and fixed. **This is an approximation, not real Django rendering.** |

The pure deadline tests cover hourly deadlines (including weekends and the
clock change), working days, England vs Scotland bank holidays (Christmas,
Christmas Eve in Scotland, Easter Monday, St Andrew's Day, New Year), and every
compliance state including the at-risk thresholds.

## 3. Written but NOT executed (must be run on a machine with Django)

`repairs/test_compliance.py`: 45 Django tests in 8 classes:

| Class | What it checks |
|---|---|
| `SeededDataTest` | Bank holidays and both rule sets created by migrations; demo flags; England emergency = 24 hours |
| `RuleSelectionTest` | Fallback rule; England hourly rule; England Christmas skipping; Scotland St Andrew's Day; switching keeps old deadlines; deadline history; report form uses active rules |
| `CaseStateTest` | Overdue / at risk / on track on saved cases; rule-set thresholds; date-only legacy cases; met and missed |
| `WorkflowTest` | Full valid workflow and audit entries; skipping In Progress rejected; going backwards rejected; completed case cannot be reassigned; reassignment logged; other contractor gets 404; tenant gets 403; function-level checks |
| `DashboardTest` | Totals, completed, outstanding, overdue, at risk, on-time %; status chart counts; severity and region statistics; date/status/severity/region filters; invalid date range; empty dashboard; problem list |
| `PermissionTest` | Dashboard, CSV and rules page are manager-only; anonymous users redirected; only managers can switch rules; switching requires POST |
| `CsvReportTest` | Header, rows, outcomes, demo column, completion time, filters, formula-injection protection |
| `ImportBankHolidaysTest` | Import from file adds only missing days and skips Northern Ireland |

The 15 existing tests in `repairs/tests.py` must also still pass. One line was
changed there because the field `DeadlineRule.working_days` was renamed to `period`.

### Run them

```
python manage.py makemigrations --check --dry-run   # expect: "No changes detected"
python manage.py migrate
python -m pytest -v
```

Expected total: 90 tests (15 existing + 30 deadline + 45 compliance). GitHub
Actions runs the same `python -m pytest` against PostgreSQL 17 on every push.

### Results from the student's own run (fill in from your terminal; do not estimate)

| Date | Where (laptop / GitHub Actions) | Command | Passed | Failed | Notes |
|---|---|---|---|---|---|
| | | `python -m pytest -v` | | | |
| | | `makemigrations --check --dry-run` | | | |

## 4. Manual test checklist

| # | Steps | Expected |
|---|---|---|
| 1 | Manager → Compliance rules → "Use these rules" on England | England shows Active; Scotland shows the button |
| 2 | Tenant reports an Emergency | All cases shows the deadline 24 hours later, with a time |
| 3 | Switch to Scotland, report another Emergency | Deadline is the next Scottish working day; case 2's deadline is unchanged |
| 4 | Contractor opens an Assigned case | Only "In Progress" is offered |
| 5 | Contractor completes the case | Audit log shows "Completed … Completed on time"; admin shows `completed_at` |
| 6 | Officer opens Assign on a completed case | "Cannot assign" panel; no form |
| 7 | Dashboard filters: Severity = Emergency | Totals change; the CSV download respects the filter |
| 8 | Log in as Housing Officer, open `/dashboard/compliance-report.csv` | 403 Forbidden |

## 5. Known limitations

* Django tests, migrations and real page rendering were not run during
  development (see section 1).
* Migrations 0005–0007 were written by hand. Run
  `makemigrations --check` to confirm they match the models.
* The `send_alerts` command was already broken before this work: it imports a
  `notify` function that does not exist. It belongs to email notifications and
  was not changed.


## Local Testing Update — 27 November 2026

The full automated test suite was subsequently executed on
a Windows development machine using VS Code and an activated
Python virtual environment.

Command: `python -m pytest -q`

### Actual results

- Total tests executed: 90
- Tests passed: 90
- Tests failed: 0
- Warnings: 9
- Execution time: 17.35 seconds
- Pass rate: 100%

The warnings relate to Django's deprecated email
`fail_silently` argument and did not cause test failures.

### Manual functional testing

- Tenant repair submission: Passed
- Housing officer contractor assignment: Passed
- Contractor workflow updates: Passed
- Manager compliance dashboard: Passed
- Overdue and at-risk indicators: Passed
- CSV report export: Passed
- Audit history: Passed
- Tested role-based access restrictions: Passed
- Administrator access: Passed

These results supersede the earlier automated testing
limitations recorded during initial development.

The email deprecation warnings and outstanding security
improvements remain areas for further development.

### Database and Migration Verification

Date: 27 November 2026

- Migration consistency check: Passed.
- Result: No changes detected.
- Database connection: Successful.
- All seven repairs migrations are applied.
- No outstanding model migration changes detected.

## Final Integrated Testing — 2 December 2026

Following the integration of all three members' contributions, I performed additional system verification.

### Automated testing

- Full test suite: 162 passed, 0 failed.
- CSV regression tests: 5 passed.
- Notification preference tests: 6 passed.
- Final regression testing after the CSV improvement: 162 passed in 49.13 seconds.
- Seven existing email deprecation warnings remain.

### Manual integration testing

- All five user account types accessed successfully.
- Complete repair lifecycle verified.
- Deadline calculations and compliance dashboard verified.
- Overdue and at-risk notifications verified.
- Duplicate notification prevention verified.
- PDF and CSV exports verified.
- Selected role-based access restrictions verified.
- Tenant feedback and notification preferences tested.
- All eleven repairs database migrations successfully applied.

### Final improvement

Renamed the CSV column from "Rules region" to "Bank holiday calendar" to accurately describe the exported data. Updated the corresponding automated test without changing the deadline calculation logic or database structure.

### Known limitations

External email delivery was not tested because the application uses the console email backend during local development. Existing email deprecation warnings and remaining presentation improvements are allocated to the relevant group members for review.