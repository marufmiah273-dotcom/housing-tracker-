# UML Use Case Diagram

![Use case diagram for the Repair Compliance Tracker](use-case-diagram.png)

| File | Purpose |
|------|---------|
| `use-case-diagram.png` | Image for the README and reports |
| `use-case-diagram.svg` | Scalable version for printing |
| `use-case-diagram.puml` | Editable PlantUML source |

## Actors

| Actor | Description |
|-------|-------------|
| Visitor | Anyone who opens the site before logging in. |
| Logged-in User {abstract} | Any account after login. It is not a real role; all roles inherit its use cases. |
| Tenant | Reports repairs and follows their own reports. |
| Contractor | Works on the cases assigned to them. |
| Housing Officer | Sees all cases and assigns contractors. |
| Manager | Monitors compliance and chooses the rule set. Inherits all Housing Officer use cases. |
| Administrator | Django staff user. Creates accounts and manages data in Django admin. |
| Email Service (SMTP) | External system that delivers email notifications. |
| Windows Task Scheduler | Runs the alert and retry commands on a schedule. |
| GOV.UK Bank Holidays API | Source of bank holiday dates (JSON). |

There is no self-registration. The Administrator creates every account and adds it to one of the groups Tenant, Housing Officer, Contractor or Manager.

## Use cases and where they are in the code

| Use case | Actor | Code |
|----------|-------|------|
| Log in (accept terms) | Visitor | `accounts/login/` (Django auth, `registration/login.html`) |
| View terms and conditions | Visitor | `terms/` → `views.terms` |
| Log out | Logged-in User | `accounts/logout/` |
| View notifications and mark as read | Logged-in User | `notifications/`, `notifications/read-all/`, `notifications/<id>/read/`, `notifications/<id>/open/` |
| Manage profile and alert settings | Logged-in User | `profile/` → `views.profile` |
| Submit repair report (optional photo) | Tenant | `report/new/` → `views.report_create`, `image_safety.py` |
| Track my reports (progress and deadline) | Tenant | `my-reports/` → `views.my_reports` |
| Download report PDF «extend» | Tenant | `my-reports/<id>/pdf/` → `views.my_report_pdf`, `pdf.py` |
| Rate completed repair «extend» [when completed] | Tenant | `my-reports/<id>/feedback/` → `views.case_feedback` |
| View assigned cases | Contractor | `my-cases/` → `views.my_cases` |
| Update repair status (start / complete) | Contractor | `my-cases/<id>/update/` → `views.case_update`, `workflow.py` |
| View and search all cases | Housing Officer, Manager | `cases/` → `views.case_list` |
| Assign or reassign contractor | Housing Officer, Manager | `cases/<id>/assign/` → `views.case_assign`, `workflow.py` |
| View compliance dashboard (filters) | Manager | `dashboard/` → `views.dashboard`, `compliance.py` |
| Export compliance report (CSV) «extend» | Manager | `dashboard/compliance-report.csv` → `views.compliance_csv` |
| Choose active rule set (England / Scotland) | Manager | `compliance/rules/`, `compliance/rules/<id>/activate/` |
| Create user accounts and assign roles | Administrator | Django admin, `admin.py` (`RepairUserAdmin`) |
| Manage deadline rules and bank holidays | Administrator | Django admin, `admin.py` (`RuleSetAdmin`, `BankHolidayAdmin`) |
| Import bank holidays «extend» | Administrator, GOV.UK API | `manage.py import_bank_holidays` |
| View audit log | Administrator | Django admin, `admin.py` (`AuditLogAdmin`) |
| Calculate repair deadline «include» | System | `compliance.assign_deadline`, `deadlines.py` |
| Send notification (in-app / email) «include» | System, Email Service | `notifications.py`, `signals.py` |
| Send deadline alerts (at risk / overdue) | Windows Task Scheduler | `manage.py send_alerts` |
| Retry failed emails | Windows Task Scheduler, Email Service | `manage.py retry_failed_notifications` |

## Relationships

- **Generalisation:** Logged-in User inherits from Visitor. Tenant, Contractor, Housing Officer and Administrator inherit from Logged-in User. Manager inherits from Housing Officer, because both groups can view all cases and assign contractors.
- **«include»:** submitting a report always calculates a deadline and sends notifications. Assigning a contractor, updating a status and deadline alerts always send notifications.
- **«extend»:** downloading a PDF and rating a repair are optional extras of tracking reports, and rating is only possible when the repair is completed. CSV export is an optional extra of the dashboard, and importing holidays is an optional extra of managing bank holidays.
