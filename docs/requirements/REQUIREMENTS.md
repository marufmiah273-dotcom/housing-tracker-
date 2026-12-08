# Requirements Specification: Repair Compliance Tracker

| Item | Detail |
|------|--------|
| Project | Repair Compliance Tracker (Django web application) |
| Module | Software Engineering, BSc (Hons) Computer Science, Ravensbourne University London |
| Basis | Written from the implemented code (`repairs/`, `config/`, `templates/`, management commands and Django admin). Every requirement below is implemented in the code, and nothing that the code does not do is listed. Being implemented is not the same as being fully tested: the automated tests (NFR-23) cover many of these requirements but not all of them. |
| Related | [User stories](USER_STORIES.md), [UML use case diagram](../uml/README.md), [Development history](../project/DEVELOPMENT_HISTORY.md) |

---

## 1. Introduction

### 1.1 Purpose
This document states what the Repair Compliance Tracker must do (functional requirements) and how well it must do it (non-functional requirements). It also lists the business rules for repair deadlines, the constraints, and what is out of scope.

### 1.2 Scope
The system lets tenants report housing repairs, lets housing officers assign contractors, lets contractors update repair progress, and lets managers check whether repairs are completed within deadlines set by England or Scotland rules. Administrators manage accounts and reference data through Django admin. Background commands send deadline alerts, retry failed emails and import bank holidays.

### 1.3 Terms used

| Term | Meaning |
|------|---------|
| Report | The repair problem a tenant submits (description, severity, optional photo). |
| Case | The work item created from one report. It holds the status, contractor and deadline. |
| Severity | Emergency, Significant or Routine. |
| Rule set | A group of deadline rules for one country (England or Scotland). Only one is active at a time. |
| Working day | Monday to Friday, not a bank holiday in the rule set's region. |
| Compliance state | On track, At risk, Overdue, Completed on time, Completed late, Completed (time not recorded) or No deadline. |
| Audit log | A permanent record of every action on a case. |

### 1.4 Requirement format
Each requirement has an ID and uses "shall". The **Code** column shows where the requirement is implemented, so it can be tested and traced.

---

## 2. Stakeholders, users and access

### 2.1 Stakeholders and their needs

The needs below come from what the system was built to do. Each need links to the user stories that meet it.

| Stakeholder | Main needs | Met by |
|-------------|-----------|--------|
| **Tenant** | Report a repair quickly, with a photo; know when it will be fixed; be kept informed; keep photos and personal details private; get safety advice in an emergency | US-09 to US-19 |
| **Housing Officer** | See every case in one place; assign the right contractor quickly; spot cases that are at risk or late | US-23 to US-28 |
| **Contractor** | See only their own jobs, soonest deadline first; record progress simply; be told about new jobs | US-20 to US-22 |
| **Manager** | Evidence that repairs meet deadlines; apply the right country's rules; export data for reports | US-29 to US-33 |
| **Administrator** | Control who can use the system and with which role; keep rules and bank holidays up to date; run the system safely | US-34 to US-42 |
| **Landlord organisation** | Meet legal repair timescales (Awaab's Law in England, Right to Repair and damp and mould rules in Scotland); keep a reliable record of every action as evidence | BR-01 to BR-11, US-40 |

### 2.2 User roles

| Role | How the role is given | Main purpose |
|------|----------------------|--------------|
| Visitor | Not logged in | Log in and read the terms and conditions. |
| Tenant | Member of the `Tenant` group | Report repairs and follow their own reports. |
| Contractor | Member of the `Contractor` group | Update the repairs assigned to them. |
| Housing Officer | Member of the `Housing Officer` group | View all cases and assign contractors. |
| Manager | Member of the `Manager` group | Everything a Housing Officer can do, plus compliance monitoring and rule set choice. |
| Administrator | Django `is_staff` or superuser | Manage accounts, cases, rules, holidays and the audit log in Django admin. |

### 2.3 Access rules

| ID | Requirement | Code |
|----|-------------|------|
| AR-01 | The system shall not offer self-registration. Accounts shall only be created by an Administrator in Django admin. | `admin.py` (`RepairUserAdmin`) |
| AR-02 | The system shall require login for every page except the login page and the terms and conditions page. | `@login_required` in `views.py` |
| AR-03 | The system shall decide a user's role from their Django group membership. | `views.user_in_groups`, `context_processors.roles` |
| AR-04 | The system shall treat a non-staff account with no group as a Tenant, so that older accounts keep working. | `views.may_submit_as_tenant`, `context_processors.roles` |
| AR-05 | The system shall show each user only the menu links for their own role, plus the unread notification count. | `context_processors.roles`, `base.html` |
| AR-06 | The system shall return a "403 Forbidden" page when a user opens a page their role cannot use, and a "404 Not Found" page for a missing page or for another user's record. | `views.permission_denied`, `views.page_not_found` |
| AR-07 | The system shall only allow Django admin access to staff or superuser accounts. | Django admin |

---

## 3. Functional requirements

### 3.1 Login and general pages

| ID | Requirement | Code |
|----|-------------|------|
| FR-01 | The system shall let a user log in with a username and password. | `accounts/login/`, `registration/login.html` |
| FR-02 | The login form shall require the user to tick "I agree to the terms and conditions" before logging in. | `registration/login.html` |
| FR-03 | The system shall show "Wrong username or password" when login fails. | `registration/login.html` |
| FR-04 | The system shall let a logged-in user log out (POST request) and then return them to the login page. | `accounts/logout/`, `LOGOUT_REDIRECT_URL` |
| FR-05 | The system shall show a terms and conditions page that anyone can read without logging in. | `views.terms`, `terms.html` |
| FR-06 | After login, the system shall show a home page with a greeting, the number of the user's repairs in progress and completed, the unread update count, the latest report with its progress and deadline countdown, the most recent notification, and quick links for the user's role. | `views.home`, `home.html` |
| FR-07 | The home page shall show a gas safety message with the gas emergency number. | `home.html` |
| FR-08 | The system shall let each user switch between light and dark mode. The choice shall be remembered in the browser, and the first visit shall follow the device setting. | `base.html` |

### 3.2 Tenant: reporting a repair

| ID | Requirement | Code |
|----|-------------|------|
| FR-09 | The system shall let a Tenant submit a repair report with a description, a severity (Emergency, Significant or Routine) and an optional photo. | `views.report_create`, `forms.ReportForm` |
| FR-10 | The system shall reject an empty description and a description longer than 5,000 characters. | `ReportForm.clean_description` |
| FR-11 | When "Emergency" is selected, the form shall show a warning to leave the property and call 999 (or the gas emergency number) before sending the report. | `report_form.html` |
| FR-12 | The system shall accept only real JPEG, PNG or WebP images of 5 MB or less and no more than 25 million pixels, checking the file content rather than the file name. | `image_safety.clean_image` |
| FR-13 | The system shall save a cleaned copy of each photo with its metadata (such as GPS location) removed and with a new random file name. | `image_safety.clean_image` |
| FR-14 | When a report is submitted, the system shall create a case with status "Reported", calculate its deadline (see section 4), record the deadline in the deadline history and add a "Report submitted" audit log entry. | `views.report_create`, `compliance.assign_deadline` |
| FR-15 | When a report is submitted, the system shall notify the Tenant ("Report received") and every active Housing Officer and Manager ("New repair report"). | `notifications.notify_report_submitted` |
| FR-16 | If a notification fails, the report shall still be saved and the Tenant shall still see the confirmation page. | `views.report_create` |
| FR-17 | After a successful report, the system shall show a confirmation page with links to go home or report another repair. | `views.report_done`, `report_done.html` |

### 3.3 Tenant: following reports

| ID | Requirement | Code |
|----|-------------|------|
| FR-18 | The system shall show a Tenant a list of only their own reports, newest first. | `views.my_reports` |
| FR-19 | For each report, the system shall show a progress tracker (Reported, Contractor assigned, Work in progress, Completed), the deadline with a countdown in hours or working days, and the full case history from the audit log. | `views.my_reports`, `annotate_tenant_deadlines`, `my_reports.html` |
| FR-20 | The countdown shall skip weekends and the bank holidays of the case's region, and shall show "Due today", "Due now" or "Overdue" where relevant. | `views.annotate_tenant_deadlines` |
| FR-21 | The system shall let a Tenant download a PDF of their own report, containing the case details, the problem description and the audit log history. | `views.my_report_pdf`, `pdf.build_case_pdf` |
| FR-22 | The system shall let a Tenant rate a completed repair from 1 to 5 stars with an optional comment of up to 1,000 characters, and shall record the rating in the audit log. | `views.case_feedback` |
| FR-23 | The system shall only accept a rating when the case is completed and belongs to the Tenant. | `views.case_feedback` |

### 3.4 Contractor

| ID | Requirement | Code |
|----|-------------|------|
| FR-24 | The system shall show a Contractor only the cases assigned to them, soonest deadline first. | `views.my_cases` |
| FR-25 | The system shall let a Contractor change the status of their own case from Assigned to In Progress, and from In Progress to Completed. Only the next valid status shall be offered. | `views.case_update`, `workflow.py`, `forms.StatusForm` |
| FR-26 | When a case is completed, the system shall record the completion time and add an audit log entry saying whether it was completed on time or late. | `workflow.change_status` |
| FR-27 | A Contractor who opens a case that is not assigned to them shall get a "404 Not Found" page. | `views.case_update` |

### 3.5 Housing Officer (and Manager)

| ID | Requirement | Code |
|----|-------------|------|
| FR-28 | The system shall show Housing Officers and Managers a list of all cases, soonest deadline first, with problem, urgency, status, contractor, deadline and compliance alert. Overdue and at-risk cases shall be highlighted. | `views.case_list`, `case_list.html` |
| FR-29 | The case list shall have a search box that filters the rows on the page. | `case_list.html`, `base.html` |
| FR-30 | The system shall let a Housing Officer or Manager assign a contractor to a case, choosing only from active accounts in the Contractor group. | `views.case_assign`, `forms.AssignForm` |
| FR-31 | The system shall allow reassignment while a case is Assigned or In Progress. Reassignment shall set the status back to Assigned and be recorded in the audit log. | `workflow.TRANSITIONS`, `workflow.change_status` |
| FR-32 | The system shall not allow a completed case to be reassigned. | `workflow.TRANSITIONS`, `case_assign.html` |

### 3.6 Workflow and audit

| ID | Requirement | Code |
|----|-------------|------|
| FR-33 | Case status shall only move Reported → Assigned → In Progress → Completed, with reassignment back to Assigned as in FR-31. Completed shall be final in the normal pages. | `workflow.TRANSITIONS` |
| FR-34 | Only Housing Officers and Managers shall set "Assigned". Only the assigned Contractor shall set "In Progress" or "Completed". | `workflow.WHO_MAY_SET`, `workflow.check_transition` |
| FR-35 | The system shall lock a case while its status changes, so changes to the same case are applied one at a time and each is checked against the latest status. | `workflow.change_status` (`select_for_update`) |
| FR-36 | The system shall write an audit log entry (time, user, action) for every report submission, assignment, status change, rating and admin edit. | `views.py`, `workflow.py`, `admin.py` |

### 3.7 Notifications

| ID | Requirement | Code |
|----|-------------|------|
| FR-37 | When a contractor is assigned or reassigned, the system shall notify the Tenant and the Contractor. | `signals.py`, `notifications.notify_assigned` |
| FR-38 | When a status changes, the system shall notify the Tenant. For "In Progress" and "Completed", it shall also notify every Housing Officer and Manager. | `notifications.notify_status_changed` |
| FR-39 | The system shall deliver each notification in the app and/or by email, following each user's "Show alerts in the app" and "Email me about updates" settings. Email shall only be sent to users who have an email address. Inactive users shall not be notified. | `notifications.notify_user`, `wants_app`, `wants_email` |
| FR-40 | Each email shall include a link to the notifications page. | `notifications._email_footer`, `SITE_URL` |
| FR-41 | The system shall not send the same notification twice to the same user on the same channel. | `NotificationDelivery` model, `notifications.py` |
| FR-42 | The system shall show each user only their own notifications, newest first, 20 per page, with "All" and "Unread" filters. | `views.notifications` |
| FR-43 | The system shall let a user mark one notification as read, mark all as read, or open the related case. Opening a case shall mark the notification as read. | `views.notification_read`, `notifications_read_all`, `notification_open` |
| FR-44 | "View case" shall go to the page the user's role is allowed to see: My reports for the Tenant, Update case for the assigned Contractor, and Assign case for Housing Officers and Managers. | `notifications.notification_link` |
| FR-45 | Viewing the notifications page shall not mark notifications as read. | `views.notifications` |

### 3.8 Profile

| ID | Requirement | Code |
|----|-------------|------|
| FR-46 | The system shall let every user update their email address (checked for a valid format, or left blank) and phone number, and switch email and in-app notifications on or off. | `views.profile`, `profile.html` |
| FR-47 | The system shall let a Tenant also set the best time to visit (morning, afternoon or any time) and an access note of up to 500 characters. These are shown only on the tenant's own profile page (see section 6.2). | `views.profile` |

### 3.9 Repair photos

| ID | Requirement | Code |
|----|-------------|------|
| FR-48 | The system shall only show a repair photo to the Tenant who reported it, the assigned Contractor, Housing Officers, Managers and staff. | `views.report_photo` |
| FR-49 | Photos shall be served through this permission-checked page, not from a public media folder. | `config/urls.py`, `views.report_photo` |

### 3.10 Manager: compliance monitoring

| ID | Requirement | Code |
|----|-------------|------|
| FR-50 | The system shall show Managers a compliance dashboard with totals for all, completed, outstanding, overdue and at-risk cases, and the percentage completed on time. | `views.dashboard`, `compliance.dashboard_stats` |
| FR-51 | The dashboard shall break cases down by status, by deadline outcome, by severity and by region (England and Wales, Scotland, or fallback rule), and list the overdue and at-risk cases. | `compliance.dashboard_stats`, `dashboard.html` |
| FR-52 | The dashboard shall be filtered by reported date range, status, severity and region. A "from" date after the "to" date shall be rejected with an error message. | `forms.DashboardFilterForm`, `compliance.filter_cases` |
| FR-53 | The dashboard shall show which rule set is used for new reports, with a link to change it. | `dashboard.html` |
| FR-54 | The system shall let a Manager download the compliance report as a CSV file, using the same filters as the dashboard. | `views.compliance_csv` |
| FR-55 | The CSV shall have 13 columns: case reference, report ID, reported at, severity, status, bank holiday calendar, rule applied, demonstration-only rule, deadline, completed at, compliance outcome, contractor and description. It shall open correctly in Excel (UTF-8). | `compliance.CSV_HEADER`, `compliance.csv_rows` |
| FR-56 | The system shall show Managers every rule set with its rules (severity, deadline, what must be done, whether it is a legal requirement or demonstration only, and the official source), its holiday calendar and its at-risk thresholds. | `views.compliance_rules`, `compliance_rules.html` |
| FR-57 | The system shall let a Manager make a rule set active. The previously active rule set shall be switched off, and a message shall confirm that only new reports use the new rules. | `views.activate_rule_set`, `compliance.activate_rule_set` |
| FR-58 | The rules page shall show how many bank holidays each calendar holds and the date range they cover. | `compliance.calendar_summary` |

### 3.11 Administrator (Django admin)

| ID | Requirement | Code |
|----|-------------|------|
| FR-59 | The system shall let an Administrator create, edit and deactivate user accounts and put them into role groups. The user list shall show each user's roles and be filtered by group, staff and active status. | `admin.RepairUserAdmin` |
| FR-60 | The admin home page shall show repair statistics: totals, open and overdue cases, a chart of cases by status, new reports per day for the last 14 days, cases by urgency, overdue cases and the latest audit log entries. | `admin.dashboard_index`, `admin._repair_stats` |
| FR-61 | The system shall let an Administrator view, search and filter cases. It shall also let them edit a case, change a deadline manually (recorded in the deadline history), mark selected cases as completed and export selected cases to CSV. Every change shall be recorded in the audit log. | `admin.CaseAdmin` |
| FR-62 | The system shall let an Administrator view and search reports, with a photo thumbnail. | `admin.ReportAdmin` |
| FR-63 | The system shall let an Administrator create and edit rule sets and their deadline rules. | `admin.RuleSetAdmin` |
| FR-64 | The system shall let an Administrator add, edit and search bank holidays by region. | `admin.BankHolidayAdmin` |
| FR-65 | The system shall let an Administrator view and search the audit log. In Django admin, audit log and deadline history entries shall be read-only, with no option to add, edit or delete them. | `admin.AuditLogAdmin`, `AuditLogInline`, `DeadlineHistoryInline` |

### 3.12 Background commands

| ID | Requirement | Code |
|----|-------------|------|
| FR-66 | The `send_alerts` command shall find open cases that are At risk or Overdue and notify all Housing Officers and Managers, the Tenant and the Contractor. | `commands/send_alerts.py`, `notifications.notify_case_alert` |
| FR-67 | `send_alerts` shall send each alert type (At risk, Overdue) only once per case and recipient, so it can run many times safely. It shall have a `--dry-run` option that lists cases without sending anything. A failure on one case shall not stop the others. | `commands/send_alerts.py` |
| FR-68 | The `retry_failed_notifications` command shall resend failed emails (up to `--limit`, default 100, maximum 1,000) without resending emails that were already sent. | `commands/retry_failed_notifications.py` |
| FR-69 | The `import_bank_holidays` command shall import England and Wales and Scotland bank holidays from the GOV.UK JSON feed, or from a saved file with `--file`. It shall only add missing days and never delete existing ones. | `commands/import_bank_holidays.py` |

---

## 4. Business rules (deadlines and compliance)

| ID | Rule | Code |
|----|------|------|
| BR-01 | A case's deadline shall be calculated from the report time, using the active rule set's rule for the report's severity. | `compliance.choose_rule`, `assign_deadline` |
| BR-02 | Two deadline units are supported. **Hours:** real clock hours, including weekends and bank holidays. **Working days:** Monday to Friday, skipping the bank holidays of the rule set's region. | `deadlines.calculate_deadline` |
| BR-03 | For working days, day 1 is the first working day after the report, and the deadline is 23:59:59 (UK time) on the last working day. | `deadlines.add_working_days`, `end_of_day` |
| BR-04 | All calendar calculations shall use UK time (Europe/London), and clock changes shall be handled correctly. | `deadlines.UK_TZ` |
| BR-05 | If no rule set is active, or the active rule set has no rule for a severity, the fallback rule shall apply: Emergency 1, Significant 5, Routine 10 working days, weekends skipped, no bank holidays. It shall be labelled "demonstration only". | `compliance.FALLBACK_WORKING_DAYS` |
| BR-06 | Two rule sets are provided. **England (Awaab's Law, social housing):** Emergency 24 hours, Significant 10 working days, Routine 20 working days (demonstration only). **Scotland (Right to Repair and damp/mould rules):** Emergency 1 working day, Significant 10 working days, Routine 20 working days (demonstration only). The rule notes explain the simplifications: for Significant, only the investigation deadline is tracked, and Scotland's 1-working-day limit applies by law only to qualifying repairs. | migration `0006_england_scotland_rule_sets` |
| BR-07 | Only one rule set shall be active at a time. | `RuleSet.save` |
| BR-08 | Changing the active rule set shall only affect new reports. Existing cases shall keep their deadline, and the rule used shall be stored on each case. | `Case` fields, `compliance.activate_rule_set` |
| BR-09 | The code shall only create new deadline history entries, never update them, and the entries shall be read-only in Django admin, so earlier deadlines stay on record. | `DeadlineHistory` |
| BR-10 | An open case shall be **Overdue** after its deadline. It shall be **At risk** when an hourly deadline is within the rule set's at-risk hours (default 6), or a working-day deadline is within its at-risk working days (default 2). Otherwise it shall be **On track**. | `deadlines.deadline_state` |
| BR-11 | A completed case shall be **Completed on time** if finished on or before the deadline, **Completed late** if finished after it, or **Completed (time not recorded)** if no completion time exists. The on-time percentage shall only count cases with a recorded completion time. | `deadlines.deadline_state`, `compliance.summarise` |

---

## 5. Non-functional requirements

### 5.1 Security

| ID | Requirement | Code |
|----|-------------|------|
| NFR-01 | Every page shall check the user's role on the server, not only by hiding links. | `views.py` |
| NFR-02 | Users shall only reach their own data: own reports, own PDFs, own notifications, own assigned cases. Another user's record shall return 404, so its existence is not revealed. | `views.py` (`get_object_or_404` with owner filter) |
| NFR-03 | Every action that changes data shall use POST with CSRF protection. | `@require_POST`, `CsrfViewMiddleware` |
| NFR-04 | Passwords shall be checked by Django's password validators (similarity, minimum length, common passwords, numeric only). | `AUTH_PASSWORD_VALIDATORS` |
| NFR-05 | Uploads shall be limited in size (5 MB file, 6 MB request) and only real image content shall be accepted. | `settings.py`, `image_safety.py` |
| NFR-06 | Photo and PDF responses shall not be cached and shall not be treated as other content types. Photos shall be sandboxed, and any non-image file shall only be offered as a download. | `views.report_photo`, `views.my_report_pdf` |
| NFR-07 | CSV values that start with `=`, `+`, `-` or `@` shall be made safe, so a spreadsheet does not run them as formulas. | `compliance.safe_csv_value` |
| NFR-08 | In production (DEBUG off), the application shall refuse to start with a missing, placeholder or weak secret key, or with missing or wildcard allowed hosts. | `security.py` |
| NFR-09 | In production, the application shall use secure cookies, redirect to HTTPS and use HSTS. In all modes, it shall block framing of its pages, use a same-origin referrer policy and set HTTP-only, SameSite cookies. | `settings.py` |
| NFR-10 | Secrets (database password, secret key, email password) shall come from environment variables or a `.env` file that is not committed to Git. | `settings.py`, `.gitignore`, `.env.example` |

### 5.2 Privacy

| ID | Requirement | Code |
|----|-------------|------|
| NFR-11 | Photo metadata such as GPS location shall be removed, and the original file name shall not be stored. | `image_safety.py` |
| NFR-12 | Each user shall control whether they receive email and in-app notifications. | `Profile.email_updates`, `Profile.app_alerts` |

### 5.3 Reliability and data integrity

| ID | Requirement | Code |
|----|-------------|------|
| NFR-13 | A failed notification shall never undo a report or a status change. Failed emails shall be stored with the error and kept for retry. | `views.report_create`, `signals.py`, `NotificationDelivery` |
| NFR-14 | Status changes shall be atomic and the case row locked, so the data stays correct when users act at the same time. | `workflow.change_status` |
| NFR-15 | The database shall enforce uniqueness of one rule per severity per rule set, one holiday per date per region, one alert type per case, and one delivery per user, event and channel. | `models.py` constraints |
| NFR-16 | The audit log and deadline history shall be read-only in admin. | `admin.py` |

### 5.4 Usability

| ID | Requirement | Code |
|----|-------------|------|
| NFR-17 | Pages shall use clear, plain English labels and helpful empty-state messages (for example "No reports yet"). | `templates/` |
| NFR-18 | The layout shall adapt to small screens (mobile width). | CSS media queries in `templates/` |
| NFR-19 | The interface shall offer light and dark themes. | `base.html` |
| NFR-20 | Form errors shall be shown next to the form with a clear message, for example an invalid image or an invalid date range. | `forms.py`, `templates/` |
| NFR-29 | Pages shall include basic accessibility features: the page language is set (`lang="en"`), keyboard focus is clearly visible, form fields have labels, the dashboard filter form and charts have `aria-label`s, the unread count has an `aria-label`, and repair photos have alt text. | `base.html`, `dashboard.html`, `my_reports.html`, `registration/login.html` |

### 5.5 Maintainability and testing

| ID | Requirement | Code |
|----|-------------|------|
| NFR-21 | The deadline calculation shall be plain Python with no Django imports, so it can be unit tested on its own. | `deadlines.py`, `test_deadlines.py` |
| NFR-22 | Workflow rules shall be kept in one module, and every status change shall go through it. | `workflow.py` |
| NFR-23 | The project shall have automated tests run with pytest: 181 test functions across six test files. | `repairs/test_*.py`, `repairs/tests.py` |
| NFR-24 | On every push and pull request, GitHub Actions shall run the Django system check, the migration check, the migrations, all tests and the production `check --deploy` against PostgreSQL 17. | `.github/workflows/ci.yml` |

### 5.6 Platform and environment

| ID | Requirement | Code |
|----|-------------|------|
| NFR-25 | The system shall run on Python 3.13, Django 6.1.3 and PostgreSQL, with dependencies pinned in `requirements.txt` (including Pillow for images and ReportLab for PDFs). | `requirements.txt`, `ci.yml` |
| NFR-26 | The system shall be set up and run on Windows with VS Code and PowerShell, as described in the README. | `README.md`, `tools/verify_member3.ps1` |
| NFR-27 | In development, emails shall be printed to the console. In production, SMTP shall be used and configured through environment variables. Tests shall use an in-memory email backend. | `settings.py` |
| NFR-28 | The system time zone shall be Europe/London. | `settings.TIME_ZONE` |

---

## 6. Constraints and assumptions

### 6.1 Project constraints

- **Team:** three students (Member 1, Member 2 and Member 3).
- **Development time:** about four weeks. The Git history runs from 7 November 2026 (first commit) to 3 December 2026 (final merge).
- **Budget:** the system needs no paid software or services. It uses only free, open-source software (Python, Django, PostgreSQL, Pillow, ReportLab, pytest) and free tools (VS Code, Git and GitHub).
- **Team availability:** work happened in bursts rather than evenly. The Git history shows a gap between 14 and 27 November, and most commits were made in the last week.

### 6.2 Technical constraints and assumptions

- The background commands do not run by themselves. `send_alerts` and `retry_failed_notifications` must be scheduled by an administrator, for example with Windows Task Scheduler (see `docs/WINDOWS_TASK_SCHEDULER.md`).
- Real email delivery needs SMTP settings. Without them, emails only appear in the console.
- Only England and Wales and Scotland are supported. Northern Ireland holidays are skipped.
- The two rule sets are added by the migrations but are **not active** by default. Until a Manager activates one, new reports use the fallback rule (BR-05).
- Role groups (Tenant, Housing Officer, Contractor, Manager) must be created in Django admin during setup.
- The terms and conditions page still contains placeholders for the organisation name, privacy link and contact email.
- Accessibility has not been formally tested (no screen reader test, keyboard-only walkthrough or automated accessibility check), and there is no "skip to content" link. NFR-29 lists only the features that exist in the code.
- No measurable performance target (for example page load time or number of users) has been set or tested.
- The tenant's phone number, best time to visit and access note are saved, but no page shows them to the assigned contractor (and `Profile` is not in Django admin). The profile page text "Your contact details help the contractor reach you" is therefore not yet true.

---

## 7. Out of scope (not in this version)

These are not requirements of the current system and are listed so that the scope is clear:

- Self-registration of new users.
- A password reset link on the login page.
- Login rate limiting or account lockout.
- A comments or messaging feature between tenants and contractors.
- A separate case detail page for tenants (they use My reports).
- A "case owner" officer. Alerts go to every Housing Officer and Manager.
- Northern Ireland rules and holidays.
- Built-in automatic scheduling of background commands.
- Showing tenant contact and access details to the assigned contractor.

---

## 8. Traceability to the use case diagram

| Use case | Requirements |
|----------|--------------|
| Log in (accept terms) | FR-01 to FR-03 |
| View terms and conditions | FR-05 |
| Log out | FR-04 |
| View notifications and mark as read | FR-42 to FR-45 |
| Manage profile and alert settings | FR-46, FR-47 |
| Submit repair report (optional photo) | FR-09 to FR-17 |
| Track my reports | FR-18 to FR-20 |
| Download report PDF | FR-21 |
| Rate completed repair | FR-22, FR-23 |
| View assigned cases | FR-24 |
| Update repair status | FR-25 to FR-27, FR-33 to FR-35 |
| View and search all cases | FR-28, FR-29 |
| Assign or reassign contractor | FR-30 to FR-32 |
| View compliance dashboard | FR-50 to FR-53 |
| Export compliance report (CSV) | FR-54, FR-55 |
| Choose active rule set | FR-56 to FR-58 |
| Create user accounts and assign roles | AR-01, FR-59 |
| Manage deadline rules and bank holidays | FR-63, FR-64 |
| Import bank holidays | FR-69 |
| View audit log | FR-65 |
| Calculate repair deadline | BR-01 to BR-09 |
| Send notification (in-app / email) | FR-37 to FR-41 |
| Send deadline alerts | FR-66, FR-67, BR-10 |
| Retry failed emails | FR-68 |
