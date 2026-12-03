# Testing Report

Prepared 27 November 2026. This report records **only** what was actually run,
and keeps that separate from what still has to be run.

## 1. Environment the work was prepared in

| Item | Result |
|---|---|
| Python | 3 (Linux, AI assistant's workspace) |
| Django | **Not installed**, and packages could not be installed (no network) |
| PostgreSQL server | **Not available** |
| Pillow | 12.3.0 available (the project pins 13.0.0) |
| GitHub repository | Not reachable |

So **no Django test, system check, migration or page was run.** These have
never been run for the Member 3 code, including the 31 tests in
`test_member3.py` from before this stage.

## 2. What was actually run, with real results

| Command | Result |
|---|---|
| `python -m compileall` on the whole project | **Passed**: every `.py` file compiles |
| `ruff check --select F,E9,B repairs config` (undefined names, syntax, common bugs) | **7 findings, all already in the baseline**: unused imports in `test_member3.py`, two `zip()` warnings in `test_compliance.py`, two `raise ... from` style notes. **No new findings** from this stage. |
| GitHub Actions YAML parsed with PyYAML | **Passed** |
| `python tools/check_image_safety.py repairs` (Pillow 12.3, no Django) | **22/22 passed** (output below) |
| Repository scan for hard-coded secrets | **None found** in the final project |

```
PASS JPEG accepted, renamed .jpg
PASS JPEG output re-opens as JPEG
PASS PNG accepted, renamed .png
PASS PNG output re-opens as PNG
PASS WEBP accepted, renamed .webp
PASS WEBP output re-opens as WEBP
PASS source JPEG really has EXIF
PASS EXIF/GPS removed from JPEG
PASS PNG text chunk and appended script removed
PASS PNG transparency kept
PASS CMYK JPEG converted to RGB
PASS GIF disguised as .png rejected
PASS BMP rejected
PASS plain text rejected
PASS HTML/script rejected
PASS PHP webshell rejected
PASS Windows EXE header rejected
PASS SVG rejected
PASS truncated PNG rejected
PASS over 5 MB rejected
PASS 6000x6000 pixels rejected
PASS exactly 5 MB size accepted
22/22 passed
```

## 3. First real run on the developer's laptop (27 Nov 2026, 21:50)

Run with `tools/verify_member3.ps1` on Windows, Python 3.13.3, Django 6.1.3,
Pillow 13.0.0, PostgreSQL (local development database). The full output is
saved in `docs/member3/evidence/verification_2026-11-27_21-50.txt`.

| Check | Result |
|---|---|
| `manage.py check` | No issues |
| `makemigrations --check --dry-run` | No changes detected (hand-written 0011 matches the model) |
| `migrate` | All migrations 0001–0011 applied |
| Test suite | **158 passed, 2 failed** (299 s) |
| `send_alerts --dry-run` | Ran; 0 cases (empty database) |

**Failure 1:** `test_member3.py::test_assignment_alert_targets_tenant_and_assigned_contractor`.
This was a real bug: assignment notifications were only sent by the web page, not by
`workflow.change_status()`, so assigning by any other route sent nothing.
**Fix:** `signals.py` now notifies on the "Assigned to" audit row and the view no longer
calls `notify_assigned()` itself (no duplicates).

**Failure 2:** `test_member3_integration.py::test_upload_through_the_site_is_stored_and_protected`.
This was a test bug: calling `.close()` on the streamed photo response also closed the
test database connection. **Fix:** the test now reads the response through the test client.

7 warnings: Django 6.1 says the `EMAIL_*` settings are deprecated in favour of
`MAILERS` (removal planned for 2028). See `Known_Issues.md`.

### Final results after the fixes

| Where | Result |
|---|---|
| Laptop, 27 Nov 2026 22:01 (`evidence/verification_2026-11-27_22-01.txt`) | **160 passed**, 0 failed, 7 warnings (276 s) |
| GitHub Actions on pull request #2, 29 Nov 2026 (PostgreSQL 17, Python 3.13) | All steps passed: system check, migration check, migrations, **160 passed**, production settings check |
| Manual browser test, 29 Nov 2026 | Tenant reported a repair with a photo; officer opened the case from a notification and assigned a contractor; contractor set In progress then Completed; tenant saw 4 titled notifications and used "Mark all as read"; emails printed for each role; tenant blocked from `/cases/` (403); manager activated the England rule set |

Warnings: 7 Django `EMAIL_*` deprecation warnings (see `Known_Issues.md`) and a GitHub Actions Node.js 20 notice (GitHub's own actions, not project code).

## 4. Original "not run" list (before the laptop run)

| Check | Status |
|---|---|
| `pip install -r requirements.txt` | Not run |
| `python manage.py check` | Not run |
| `python manage.py makemigrations --check --dry-run` (does 0011 match the model?) | Not run |
| `python manage.py migrate` (0008–0011 have never been applied) | Not run |
| `tests.py` (15), `test_compliance.py` (45), `test_deadlines.py` (30) — Members 1/2 | Not run here (your teammates reported earlier runs) |
| `test_member3.py` (31) | **Never run** |
| `test_member3_integration.py` (39, new) | **Never run** |
| Manual check of every page in light and dark mode | Not done |
| Real SMTP email delivery | Not done |
| GitHub Actions run | Not done |

Total test methods by count: **160** (90 + 31 + 39).

### Run everything with one command (Windows, development database)

```powershell
.\.venv\Scripts\Activate.ps1
.\tools\verify_member3.ps1
```

The script saves the real output to `docs\member3\evidence\verification_<date>.txt`.
Commit that file as evidence. If something fails, fix it before submitting,
and update this report with the real results. **Do not copy expected results
into this report.**

## 5. What the new tests cover (`repairs/test_member3_integration.py`)

| Class | Tests | Covers |
|---|---|---|
| `NotificationFeatureTests` | 13 | Creation (regression for the crash bug), titles, email with link, unread counter, mark one/all read, ownership 404, GET refused (405), CSRF refused (403), role-based links, pagination, unread filter, completion title |
| `EmailSafetyTests` | 4 | SMTP failure doesn't break a report; notification crash doesn't break a report or undo a status change; assignment emails go to the right people |
| `DeadlineReminderTests` | 4 | Overdue and approaching alerts use Member 2's `case_state()`; no duplicates on repeat runs; on-track/completed get nothing; `--dry-run` sends nothing |
| `AccessControlTests` | 11 | Anonymous redirect for 14 URLs; CSV manager-only; officer can't use manager pages; POST-only rule activation and feedback; tenant/contractor blocked from staff pages; contractor can't update another's case; tenant can't rate or see another's repair; assign form accepts active contractors only |
| `SecurePhotoTests` | 6 | Random safe name (incl. `../../` name), GPS/EXIF removed, GIF disguised as PNG rejected, script disguised as JPG rejected, upload through the site is stored privately and served with security headers to allowed roles only, rejected upload creates no report |
| `CompleteWorkflowTests` | 1 | Report → deadline → assign → start → complete → feedback through the real pages, with audit log and the exact notifications each role receives |

Photo tests write to a temporary media folder that is deleted afterwards.
(The older tests in `test_member3.py` write small test images into `media/`.
That folder is ignored by Git.)

## 6. If a test fails

1. Read the first error message and the file and line it points to.
2. Run one class on its own, e.g.
   `python -m pytest repairs/test_member3_integration.py::AccessControlTests -q`.
3. Decide whether the **code** or the **test** is wrong. Don't weaken a security test just to make it pass.
4. Record what failed and how you fixed it. That counts as development evidence, and the brief rewards reflection.

## 7. Member 3 verification on 2 December 2026

| Check | Observed result |
|---|---|
| Full suite before changes | 162 passed, with seven Django email deprecation warnings |
| Member 3 suites after the deadline formatting change | 70 passed, with the same seven warnings |
| Member 3 suites after migrating email settings to `MAILERS` | 70 passed, with no warnings reported |
| Full suite before merging the latest `main` | 162 passed, with no warnings reported |
| Full suite after resolving the merge with `main` | 181 passed and 22 subtests passed, with no warnings reported |
| Django system check | No issues identified |
| Migration consistency check | No changes detected |

The passing Member 3 tests covered notification preferences, duplicate prevention, overdue alerts, failed-email retries, protected photo access, image upload validation, and role-based access.

A separate Django shell check produced `2 December 2026` for a date-only deadline, `1 July 2026, 14:30 BST` for a timestamp at 13:30 UTC, and `Not set` for a missing deadline.

External SMTP delivery was not tested. The Windows Task Scheduler check found no matching alert or retry tasks on the development PC, so unattended execution remains unverified there.