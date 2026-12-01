# Member 1 Contribution: Repair Compliance Tracker

**Name:** Md. Maruf Miah (Member 1)
**Role:** project lead and core developer: project setup, data model, login and roles, the main pages for every user, and merging the team's work
**Repository:** `marufmiah273-dotcom/housing-tracker-` (branch `main`)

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

**My commits:** 6 of the 9 commits in the repository (4 code commits and 2
pull request merges).

| Commit | Date | What I did |
|---|---|---|
| `d7a2440` | 7 Nov 2026 | First working version: roles, workflow, alerts, rules, tests |
| `06f6ea3` | 14 Nov 2026 | Notifications (first version), tenant features, profile, PDF export |
| `7b50562` | 27 Nov 2026 | Reviewed and merged Member 2's pull request #1 |
| `2bb09f8` | 1 Dec 2026 | Reviewed and merged Member 3's pull request #2 |
| `3b2a2a8` | 1 Dec 2026 | Hourly deadline time and exact sorting on My Cases, English comments, 2 tests |
| `4164a91` | 1 Dec 2026 | New dark design for the admin login page |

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
| `repairs/test_member1.py` | 2 | Me (My Cases time and order) |
| Whole project, run on 1 Dec 2026 | **162 passed, 0 failed** | All members |

```powershell
python manage.py check
python -m pytest -q
```

Full manual testing of the system is part of Member 3's role (see
`docs/member3/Testing_Report.md`).

## 5. Evidence

All evidence is on GitHub:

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

- "Working days left" on Home and My Reports does not skip bank holidays yet.
  This belongs to Member 2's deadline work.
- "Create an account" (registration) is being added by Member 3.

## 8. Use of AI tools

I did not use AI tools for my earlier work in `d7a2440` (7 Nov 2026) and
`06f6ea3` (14 Nov 2026).

The changes on 1 December 2026 (section 3) were planned and drafted with help
from an AI assistant (Claude). I applied each change myself, checked that only
my files changed and ran all 162 tests before committing.