# System Design

Two diagrams, both drawn from the project code:
1. **System architecture**: `architecture.png` (editable source: `architecture.svg`)
2. **Entity Relationship Diagram (ERD)**: `erd.png` (editable source: `erd.dot`, Graphviz: `dot -Tpng -Gdpi=150 erd.dot -o erd.png`)

---

## 1. System architecture

![System architecture](architecture.png)

The Repair Compliance Tracker is a **Django web application built in three layers**. Users reach it through a web browser. It stores data in PostgreSQL and uses a few outside services.

| Part of the diagram | What it does | Code |
|---------------------|-------------|------|
| **Users** | Everyone uses a web browser. Their role (Tenant, Contractor, Housing Officer, Manager or Administrator) decides which pages they can open. | |
| **1. Web layer** | The pages and forms for each role, login and role checks, and Django admin for administrators. Some pages return a PDF or CSV file. | `views.py`, `urls.py`, `forms.py`, `templates/`, `admin.py` |
| **2. Business logic** | The rules of the system: the repair workflow, deadlines and compliance (England and Scotland rules), notifications, photo checks and PDF reports. | `workflow.py`, `deadlines.py`, `compliance.py`, `notifications.py`, `signals.py`, `image_safety.py`, `pdf.py` |
| **3. Data layer** | The models (Report, Case, Audit log, rules and so on). The Django ORM turns them into database tables. | `models.py` |
| **PostgreSQL database** | Stores all repair data. | `settings.py` |
| **Private photo storage** | Stores repair photos. They are only shown to users who are allowed to see them. | `views.report_photo` |
| **Email server (SMTP)** | Sends email notifications (in development, emails are printed to the console). | `notifications.py` |
| **GOV.UK** | Provides bank holiday dates, imported with `python manage.py import_bank_holidays`. | `import_bank_holidays.py` |
| **Windows Task Scheduler** | Runs the background jobs: deadline alerts and retrying failed emails. | `send_alerts.py`, `retry_failed_notifications.py` |
| **GitHub + GitHub Actions** | Stores the code and runs all the tests automatically on every push and pull request. | `.github/workflows/ci.yml` |

**Example (also shown on the diagram): a tenant reports a repair**
1. The tenant fills in the form (web layer).
2. Their role and the photo are checked.
3. The business logic sets the deadline from the active rules.
4. The data layer saves the report and case in PostgreSQL.
5. Housing officers get a notification (and an email if they want one).
6. The tenant sees "Report sent".

**Design decisions:**
- **One Django application:** simple to build, test and run for a small team.
- **Business logic kept out of the web layer:** all status changes go through `workflow.py`, so the rules are in one place and can be tested.
- **Deadline engine in plain Python:** `deadlines.py` does not depend on Django, so it can be tested on its own.
- **Notifications triggered by the audit log:** every recorded action can notify users, and a failed email never undoes the action.

---

## 2. Entity Relationship Diagram (ERD)

![Entity relationship diagram](erd.png)

The ERD shows the 11 tables in `repairs/models.py` and Django's built-in `User` and `Group` tables. It uses crow's foot notation:

| Symbol | Meaning |
|--------|---------|
| `|` (bar) | exactly one |
| `o|` (circle and bar) | zero or one |
| `o<` (circle and crow's foot) | zero or many |

**Main relationships:**

| Relationship | Meaning |
|--------------|---------|
| User 1 to 0..* Report | A tenant can submit many reports. |
| Report 1 to 1 Case | Each report opens exactly one case. |
| User 0..1 to 0..* Case | A case may have one contractor. A contractor can have many cases. |
| RuleSet 0..1 to 0..* Case | A case remembers the rule set that set its deadline. |
| RuleSet 1 to 0..* DeadlineRule | A rule set has one rule per severity (unique rule set and severity). |
| Case 1 to 0..* AuditLog | Every action on a case is recorded. |
| Case 1 to 0..* DeadlineHistory | Every deadline that was set is kept. |
| User 1 to 0..1 Profile | Each user can have one profile with contact details and alert settings. |
| User 1 to 0..* Notification | In-app notifications, optionally about a case. |
| User 1 to 0..* NotificationDelivery | One delivery record per user, event and channel (stops duplicates, allows retry). |
| Case 1 to 0..* AlertDelivery | At most one alert of each type (at risk, overdue) per case. |
| User many to many Group | The group gives the user's role. |

`BankHoliday` has no foreign key. It is linked to a rule set through the `region` value (England and Wales, or Scotland).

