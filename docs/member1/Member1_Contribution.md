# Member 1 Contribution: Repair Compliance Tracker

**Name:** Md. Maruf Miah (Member 1)
**Role:** project lead and core developer: project setup, data model, login and roles, the main pages for every user, and merging the team's work
**Repository:** `marufmiah273-dotcom/housing-tracker-`

**Development branch:** `member1-final-improvements`

---

## 1. Summary

I started the project and built the working base that the rest of the team
extended. My first commit (`d7a2440`, 7 Nov 2026) was already a working Django
application with four user roles, a repair workflow, deadline rules, alerts and
tests. One week later (`06f6ea3`, 14 Nov 2026) I added the tenant features,
profile, PDF export and the first notification system.

I also acted as the integrator for the group. I reviewed and merged Member 2's
pull request (#1) and Member 3's pull request (#2) into `main`. On 1 December
2026 I made two more improvements to my own part.

**Contribution history:** Earlier development and integration commits.

| Commit | Date | What I did |
|---|---|---|
| `d7a2440` | 7 Nov 2026 | First working version: roles, workflow, alerts, rules, tests |
| `06f6ea3` | 14 Nov 2026 | Notifications (first version), tenant features, profile, PDF export |
| `7b50562` | 27 Nov 2026 | Reviewed and merged Member 2's pull request #1 |
| `2bb09f8` | 1 Dec 2026 | Reviewed and merged Member 3's pull request #2 |
| `3b2a2a8` | 1 Dec 2026 | Hourly deadline time and exact sorting on My Cases, English comments, 2 tests |
| `4164a91` | 1 Dec 2026 | New dark design for the admin login page |
| `4f1f773` | 1 Dec 2026 | Added Member 1 contribution documentation |

## 2. What I built

### 2.1 Project setup and data model (`d7a2440`)

- Created the Django project (`config`) and the app (`repairs`).
- Designed the three core models in `repairs/models.py` (migration `0001`):
  - `Report`: the tenant, the description, the severity (emergency,
    significant or routine) and an optional photo.
  - `Case`: one case for each report, with its status, deadline and
    assigned contractor.
  - `AuditLog`: one row for every action on a case (who, what and when).
- I chose a one-to-one link between `Report` and `Case`. This keeps what the
  tenant reported separate from how the landlord handles it, so the
  tenant's original report is kept as they wrote it.

The audit log became important for the rest of the team. Member 3's
notification system listens for new audit log rows to decide who to notify, without needing
any change to the model.

### 2.2 Login and roles (`d7a2440`)

- Login and logout with Django's built-in authentication, and my own login page
  (`templates/registration/login.html`).
- Four roles using Django groups: Tenant, Housing Officer, Contractor and
  Manager. Each view checks the role before showing anything
  (`user_in_groups()` in `repairs/views.py`).
- Data is limited to its owner in the database query itself, not only hidden
  in the page. For example, a contractor can only load a case where
  `contractor=request.user`. If they type another case's number into the
  address bar, they get a 404 page. Tenants can only see their own reports
  in the same way.

### 2.3 Pages for each role (`d7a2440`, `06f6ea3`)

| User | Pages I built | Files |
|---|---|---|
| Tenant | Report a repair with a photo, confirmation page, Home with progress steps, My Reports with history | `report_form.html`, `report_done.html`, `home.html`, `my_reports.html` |
| Tenant | Rating and feedback on completed repairs, PDF copy of a report, My Profile with contact details and alert settings | `case_feedback` view, `repairs/pdf.py`, `profile.html` (migration `0004`) |
| Housing Officer | All Cases list and assigning a contractor | `case_list.html`, `case_assign.html` |
| Contractor | My Cases and status updates | `my_cases.html`, `case_update.html` |
| Manager | First version of the dashboard | `dashboard.html` |
| All users | Menu, page layout and terms page | `base.html`, `terms.html` |
| Administrators (staff only) | Styled Django admin site | `templates/admin/` |

### 2.4 First versions that teammates later extended

Some of my early features were planned as simple first versions. The team then
replaced or extended them, which was how we divided the work:

| My first version | Extended by |
|---|---|
| Deadline rule sets (`RuleSet`, `DeadlineRule`, migration `0002`) and working-day deadlines | Member 2: full England and Scotland rules, bank holidays, hourly deadlines, compliance states, CSV report |
| Manager dashboard | Member 2: filters and compliance statistics |
| In-app notifications (migration `0003`) and the `send_alerts` command | Member 3: email, duplicate prevention, retries, notification page |
| Photo upload | Member 3: real image checks, removing GPS data, permission-checked photo links |

I wrote this table so that my work and my teammates' work on the same files
are not confused.

### 2.5 Integration (`7b50562`, `2bb09f8`)

As the repository owner, I merged both teammates' pull requests into `main`.
Before my own changes on 1 December, I pulled the latest `main`, applied the
new migrations (0005 to 0011) and ran the full test suite to make sure the
merged project worked as one.

## 3. Improvements on 1 December 2026

| Change | Why |
|---|---|
| My Cases shows the date **and time** for hourly deadlines, e.g. "2 Dec 2026, 14:30" (`my_cases.html`) | Emergency repairs are due within hours, so a date alone could make a contractor think they had the whole day |
| My Cases is sorted by the exact deadline, `order_by('deadline_at', 'deadline')` (`views.py`) | Sorting by date alone put cases due on the same day in random order. Now the most urgent job is always first |
| Code comments rewritten in English (`views.py`, `models.py`) | So the marker and any future developer can read them |
| Two tests in `repairs/test_member1.py` | To prove the time is shown and the order is correct, and to stop these features breaking later |
| Dark design for the admin login page (`templates/admin/base_site.html`) | The old page had a stray box around the button and lines between fields. The new one adds icons, a clear focus ring for keyboard users and turns animation off for users who prefer less motion |

To protect my teammates' work, I made a backup branch first, checked with
`git diff --stat` that only my files had changed (6 lines in 3 files, plus the
new test file) and only committed after all tests passed.

## 4. Testing

**Automated tests**

| Test file | Tests | Author |
|---|---|---|
| `repairs/tests.py` | 15 | Me (working days, rule sets, alerts) |
| `repairs/test_member1.py` | 21 | Me (contractor, PDF, tenant deadlines and profiles) |
| Whole project, original baseline | **162 passed, 0 failed** | All members |
| Whole project, 2 Dec 2026 | **181 passed, 0 failed, 0 warnings** | All members |

```powershell
python manage.py check
python -m pytest -q
```

Full manual testing of the system is part of Member 3's role (see
`docs/member3/Testing_Report.md`).

## 5. Evidence

Earlier committed evidence is available on GitHub:

| Evidence | Link |
|---|---|
| First working version | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| Tenant features, profile, PDF, notifications | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3) |
| Merged Member 2's work | [Pull request #1](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/1) |
| Merged Member 3's work | [Pull request #2](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/2) |
| My Cases time, sorting, tests | [`3b2a2a8`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/3b2a2a8) |
| Dark admin login page | [`4164a91`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/4164a91) |
| All my commits | [Commit history](https://github.com/marufmiah273-dotcom/housing-tracker-/commits/main) |
| Automated test runs | [GitHub Actions](https://github.com/marufmiah273-dotcom/housing-tracker-/actions) |

## 6. Reflection

Building the base first meant my early decisions affected everyone. The
`AuditLog` model is a good example. I added it so every action could be traced,
and later Member 3 used it to trigger notifications without changing the model.
On the other hand, my first deadline rules only counted weekdays. They were
fine for a first version, but Member 2 had to rebuild them for bank holidays
and hourly deadlines. If I started again, I would agree the deadline rules with
the team earlier.

Merging the pull requests taught me to pull and test before pushing, because
`main` is the version the whole team submits.

## 7. Known issues outside my part

- The tenant countdown issue was resolved on 2 December 2026 using
  Member 2's existing regional bank holiday calculation functions.
- Registration remains outside the scope of my final improvements.

## 8. Use of AI tools

I did not use AI tools for my earlier work in `d7a2440` (7 Nov 2026) and
`06f6ea3` (14 Nov 2026).

The changes on 1 December 2026 (section 3) were planned and drafted with help
from an AI assistant (Claude). I applied each change myself, checked that only
my files changed and ran all 162 tests before committing.

## 9. Improvements on 2 December 2026

I pulled the latest integrated project and created the separate
development branch `member1-final-improvements`.

The original project passed all 162 automated tests before my changes.

### 9.1 PDF deadline formatting

File: `repairs/pdf.py`

- Hourly deadlines display the exact date and time.
- Working-day deadlines retain their date-only format.
- Missing deadlines are handled safely.
- Existing PDF layout and access permissions are preserved.

Example: 03 Dec 2026, 18:00.

### 9.2 Tenant deadline improvements

Files:

- `repairs/views.py`
- `repairs/templates/home.html`
- `repairs/templates/my_reports.html`

I added a shared tenant deadline display helper using Member 2's
existing compliance and deadline calculation functions.

Improvements:

- Exact date and time for hourly deadlines.
- Hour-based countdowns for hourly repairs.
- Working-day countdowns excluding weekends and regional bank holidays.
- Accurate overdue detection using exact deadlines.
- Partial remaining hours rounded upwards.
- Correct handling of completed repairs and missing deadlines.
- Support for legacy date-only deadlines.
- Distinction between deadlines due today and future non-working days.

Both tenant pages now display consistent deadline information.

Member 2's deadline calculation engine and statutory rule sets
were not modified.

### 9.3 Role-specific profile improvements

Files:

- `repairs/views.py`
- `repairs/templates/profile.html`

Tenant accounts retain access to contact details, preferred visit
times, property access notes and notification preferences.

Housing Officers, Contractors, Managers and administrators without
the Tenant role retain contact details and notification preferences,
but no longer see irrelevant tenant-specific visit fields.

Explicit Tenant accounts and legacy ungrouped non-staff accounts
retain tenant behaviour.

Server-side checks prevent non-tenant accounts from changing hidden
visit fields through manually constructed POST requests.

Existing visit preferences are preserved when non-tenant accounts
save their contact details and notification preferences.

No database model changes were required.

## 10. Additional shared maintenance contribution

### 10.1 Django email configuration migration

File: `config/settings.py`

The original project produced seven Django deprecation warnings:

- EMAIL_BACKEND
- EMAIL_HOST
- EMAIL_PORT
- EMAIL_USE_TLS
- EMAIL_HOST_USER
- EMAIL_HOST_PASSWORD
- EMAIL_TIMEOUT

I migrated these deprecated settings to the MAILERS configuration
supported by Django 6.1.3.

The migration preserves:

- Existing email environment variable names.
- Console backend for local development.
- In-memory backend configuration for testing.
- Gmail SMTP configuration.
- Username and password environment variable fallbacks.
- TLS configuration.
- The 10-second SMTP timeout.
- The existing default sender address.

I inspected the installed Django implementation before making
the configuration change.

This was an additional shared maintenance contribution beyond
my original Member 1 responsibilities.

Member 3's notification logic was not modified.

SMTP configuration was tested with temporary environment variables
and dummy credentials. No real email was sent.

The full test suite passed after migration and all seven Django
deprecation warnings were eliminated.

Live external SMTP delivery was not tested.

## 11. Final automated testing

I expanded `repairs/test_member1.py` from 2 to 21 tests,
adding 19 new automated tests.

| Test category | Tests |
|---|---:|
| Contractor deadline display and sorting | 2 |
| PDF deadline formatting | 3 |
| Tenant deadline display and countdowns | 9 |
| Role-specific profile behaviour | 7 |
| Total Member 1 tests | 21 |

Tenant deadline tests cover both Home and My Reports.

Profile tests verify field visibility, normal profile saving,
preservation of existing data and protection against manually
constructed POST requests.

### 11.1 Full-project regression results

| Stage | Passed | Failed | Warnings |
|---|---:|---:|---:|
| Original project baseline | 162 | 0 | 7 |
| After Member 1 improvements | 181 | 0 | 7 |
| After email migration | 181 | 0 | 0 |

Final test result:

**181 passed, 22 subtests passed in 54.83s**

### 11.2 Additional verification

| Command | Result |
|---|---|
| `python -m pytest -q` | 181 passed, zero warnings |
| `python manage.py check` | No issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected |
| `git diff --check` | No whitespace errors |

Git reported a Windows LF/CRLF line-ending notice for the test file.
This was not a Python or Django error.

No additional database migrations were required.

## 12. Manual functionality and interface testing

I reviewed the relevant pages using the local Django development
server and Microsoft Edge.

| Feature | Result |
|---|---|
| Tenant Home working-day deadline | Passed |
| Tenant My Reports working-day deadline | Passed |
| Tenant Home hourly deadline | Passed |
| Tenant My Reports hourly deadline | Passed |
| Working-day PDF download | Passed |
| Controlled hourly PDF generation | Passed |
| Tenant profile field visibility | Passed |
| Housing Officer profile field visibility | Passed |
| Contractor profile field visibility | Passed |
| Manager profile field visibility | Passed |
| Administrator profile field visibility | Passed |
| Selected desktop dark mode pages | Passed |
| Selected desktop light mode pages | Passed |
| Mobile navigation and page layout | Passed |
| Mobile tenant Home and My Reports | Passed |
| Mobile tenant profile visible sections | Passed |
| Mobile Housing Officer profile | Passed by manual confirmation |
| Mobile Housing Officer light mode | Passed by manual confirmation |

### 12.1 Mobile responsiveness

Mobile testing used Microsoft Edge responsive device simulation
at approximately 400 x 564 CSS pixels.

I reviewed navigation, report cards, deadline labels, progress
indicators, profile controls and notification preferences.

No significant layout problems were observed in the reviewed areas.

### 12.2 Testing limitations

- Mobile testing used browser simulation, not a physical phone.
- Not every browser or screen size was tested.
- Some profile screenshots covered only part of the page.
- Profile saving and hidden-field protection were verified by
  automated tests rather than manual saving for every role.
- Hourly PDF generation used a controlled in-memory case.
- Working-day PDF downloading was tested through the website.
- Hourly tenant pages used a temporary local case change.
- The original case deadline values were restored afterwards.
- No active deadline rule sets were changed.
- Live external email delivery was not tested.

This review focused on my own improvements and does not replace
Member 3's wider system testing responsibilities.

## 13. Final change scope

| File | Purpose |
|---|---|
| `repairs/pdf.py` | Accurate PDF deadline formatting |
| `repairs/views.py` | Tenant countdowns and profile role handling |
| `repairs/templates/home.html` | Tenant dashboard deadlines |
| `repairs/templates/my_reports.html` | Tenant report deadlines |
| `repairs/templates/profile.html` | Role-specific profile fields |
| `repairs/test_member1.py` | Additional automated tests |
| `config/settings.py` | Shared email configuration maintenance |
| `docs/member1/Member1_Contribution.md` | Contribution documentation |

Member 2's deadline calculation engine and Member 3's notification
logic were not modified during this final phase.

No other team member's contribution documentation was modified.

## 14. Further reflection

These improvements demonstrate the importance of consistency
between backend calculations and the information shown to users.

Displaying only a date for an hourly deadline could mislead
users about the time remaining. Reusing the team's existing
deadline functions avoids duplicating compliance logic.

The profile improvements demonstrate that hiding fields in a
template is not sufficient. The backend must enforce the same
rules and preserve existing data.

The email migration demonstrates the importance of checking
framework compatibility and running regression tests before
changing shared configuration.

## 15. Additional AI tools declaration

On 2 December 2026, I used ChatGPT to assist with planning,
drafting, reviewing and testing my final improvements.

This included deadline display logic, profile role handling,
automated test development, Django email configuration migration
and contribution documentation.

I applied the changes locally, executed the commands, reviewed
the results and performed manual checks.

The reported automated test results are from my local project
execution, not estimated or generated test results.

The earlier AI declaration in section 8 remains unchanged.

## 16. GitHub CI verification and production configuration correction

After pushing my improvements to GitHub, the automated tests passed,
but the production settings check identified an email backend error
(mail.E001).

The initial MAILERS migration retained the console email backend
as the default in both development and production.

I corrected this by selecting the default email backend according
to Django's DEBUG setting:

- Development: console email backend.
- Production: SMTP email backend.
- Automated testing: in-memory email backend.
- Explicit EMAIL_BACKEND environment variable overrides are preserved.

I reproduced Member 3's GitHub production settings check locally
using temporary environment variables.

### Final verification after the correction

| Check | Result |
|---|---|
| Python syntax check | Passed |
| Production settings check | Passed, exit code 0 |
| Production email backend error | Resolved |
| Full automated regression tests | 181 passed |
| Subtests | 22 passed |
| Pytest failures | 0 |
| Pytest warnings | 0 |
| Test execution time | 52.56 seconds |
| Git whitespace check | Passed |

The existing HSTS preload warning (security.W021) remains unchanged
because enabling browser preload is a separate deployment decision.

Member 3's notification logic and GitHub Actions workflow were not
modified. Member 2's deadline calculation engine remains unchanged.

Live external SMTP delivery was not tested.

This correction demonstrates the importance of testing both normal
application functionality and production deployment configuration
before merging changes into the main branch.

The correction was prepared with assistance from ChatGPT and
applied and verified locally by me.
