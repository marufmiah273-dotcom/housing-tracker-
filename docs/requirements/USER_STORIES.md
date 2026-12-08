# User Stories: Repair Compliance Tracker

These user stories describe the implemented system from each user's point of view. Each story links to the requirement IDs in [REQUIREMENTS.md](REQUIREMENTS.md), so it can be traced to the code. The acceptance criteria use the **Given / When / Then** format, so each one can be tested.

**Format:** *As a [role], I want [goal], so that [benefit].*

## MoSCoW priorities

| Priority | Meaning in this project | Stories |
|----------|------------------------|---------|
| **Must have** | The system cannot do its main job (report, deadline, assign, repair, monitor compliance) or would be unsafe without it. | 15 |
| **Should have** | Important and expected, but the main workflow still works without it. | 19 |
| **Could have** | Makes the system nicer or faster to use, but is not needed. | 9 |
| **Won't have (this time)** | Agreed as out of scope for this version. These are **not** built (see the list at the end). | 0 |

All 43 stories are implemented in the code. Many acceptance criteria are covered by the automated tests, but not every criterion has its own test. The priority shows how important each one is to the purpose of the system, so the team can see which features had to work first.

## Summary

| ID | User story | Role | Priority |
|----|-----------|------|----------|
| US-01 | Log in | Visitor | Must |
| US-02 | Read the terms and conditions | Visitor | Should |
| US-03 | Log out | Any logged-in user | Must |
| US-04 | See my home page | Any logged-in user | Should |
| US-05 | Switch between light and dark mode | Any logged-in user | Could |
| US-06 | View my notifications | Any logged-in user | Should |
| US-07 | Mark notifications as read and open the case | Any logged-in user | Could |
| US-08 | Manage my profile and alert settings | Any logged-in user | Should |
| US-09 | Report a repair | Tenant | Must |
| US-10 | Add a photo to my report | Tenant | Should |
| US-11 | Keep my photo private | Tenant | Must |
| US-12 | See an emergency warning | Tenant | Should |
| US-13 | Get a deadline as soon as I report | Tenant | Must |
| US-14 | Be told my report was received | Tenant | Should |
| US-15 | Be told when my repair moves on | Tenant | Should |
| US-16 | Track my reports | Tenant | Must |
| US-17 | Download my report as a PDF | Tenant | Could |
| US-18 | Rate a completed repair | Tenant | Could |
| US-19 | Save my visit details | Tenant | Could |
| US-20 | See the cases assigned to me | Contractor | Must |
| US-21 | Update the repair status | Contractor | Must |
| US-22 | Be told when I get a job | Contractor | Should |
| US-23 | See all repair cases | Housing Officer | Must |
| US-24 | Search the case list | Housing Officer | Could |
| US-25 | Assign a contractor | Housing Officer | Must |
| US-26 | Reassign a contractor | Housing Officer | Should |
| US-27 | Be told about new reports and progress | Housing Officer | Should |
| US-28 | Be alerted about late work | Housing Officer | Should |
| US-29 | Monitor compliance on a dashboard | Manager | Must |
| US-30 | Filter the dashboard | Manager | Should |
| US-31 | Export a compliance report | Manager | Should |
| US-32 | View the deadline rules | Manager | Should |
| US-33 | Choose England or Scotland rules | Manager | Must |
| US-34 | Create accounts and give roles | Administrator | Must |
| US-35 | See system statistics | Administrator | Could |
| US-36 | Manage cases and reports in admin | Administrator | Should |
| US-37 | Manage rule sets and deadline rules | Administrator | Should |
| US-38 | Manage bank holidays | Administrator | Should |
| US-39 | Import bank holidays from GOV.UK | Administrator | Could |
| US-40 | Check the audit log | Administrator | Must |
| US-41 | Retry failed emails | Administrator | Could |
| US-42 | Run the system safely in production | Security and quality | Must |
| US-43 | Check every change automatically | Security and quality | Should |
---

## 1. Visitor

### US-01: Log in
*As a visitor, I want to log in with the account I was given, so that I can use the pages for my role.*

**Priority:** Must have. Without login, nobody can use the system and roles cannot be enforced.

**Acceptance criteria**
- Given I am on the login page, when I enter a correct username and password and tick "I agree to the terms and conditions", then I am logged in and taken to the home page.
- Given I enter a wrong username or password, when I press Log in, then I see "Wrong username or password. Please try again."
- Given I have not ticked the terms box, when I press Log in, then the form is not sent.
- There is no sign-up option. Accounts are created by the Administrator (see US-34).

**Requirements:** AR-01, AR-02, FR-01, FR-02, FR-03

### US-02: Read the terms and conditions
*As a visitor, I want to read the terms and conditions before I log in, so that I know the rules of the service.*

**Priority:** Should have. Users must agree to the terms at login, so they need to be able to read them.

**Acceptance criteria**
- Given I am not logged in, when I open the terms page from the login page, then I can read it without logging in.
- The page has a link back to the login page.

**Requirements:** FR-05

---

## 2. Any logged-in user

### US-03: Log out
*As a logged-in user, I want to log out, so that nobody else can use my account on this device.*

**Priority:** Must have. Ending a session is basic account security.

**Acceptance criteria**
- Given I am logged in, when I press Log out, then my session ends and I am taken to the login page.

**Requirements:** FR-04

### US-04: See my home page
*As a logged-in user, I want a home page that shows my situation at a glance, so that I know what to do next.*

**Priority:** Should have. Helps users find their next action, but every page is also in the menu.

**Acceptance criteria**
- Given I log in, when the home page opens, then I see a greeting, my number of repairs in progress and completed, and my unread update count.
- Given I have reported a repair, then I see my latest report with its progress steps and deadline countdown.
- Given I have notifications, then I see my most recent one with a link to all notifications.
- I only see the quick links for my own role, and I see the gas safety message.

**Requirements:** AR-05, FR-06, FR-07

### US-05: Switch between light and dark mode
*As a logged-in user, I want to switch between light and dark mode, so that the pages are comfortable to read.*

**Priority:** Could have. Improves comfort only. The system works fully without it.

**Acceptance criteria**
- Given I press the Dark mode button, then the theme changes at once.
- Given I come back later in the same browser, then my last choice is still used.
- Given it is my first visit, then the theme follows my device setting.

**Requirements:** FR-08, NFR-19

### US-06: View my notifications
*As a logged-in user, I want to see updates about my repairs and cases in one place, so that I do not miss anything.*

**Priority:** Should have. Keeps users informed, but cases can still be followed on their own pages.

**Acceptance criteria**
- Given I open Notifications, then I see only my own notifications, newest first, 20 per page.
- Given I choose "Unread", then only unread notifications are shown.
- Given I only view the page, then nothing is marked as read.
- The menu shows how many unread notifications I have.

**Requirements:** FR-42, FR-45, AR-05

### US-07: Mark notifications as read and open the case
*As a logged-in user, I want to mark notifications as read and go straight to the related case, so that I can keep my list tidy and act quickly.*

**Priority:** Could have. Makes notifications easier to manage, but is not needed for the main workflow.

**Acceptance criteria**
- Given an unread notification, when I press "Mark as read", then it is marked as read and I stay on the same page and filter.
- When I press "Mark all as read", then all my unread notifications are marked as read, and nobody else's.
- When I press "View case", then the notification is marked as read and I go to the page my role may see: My reports (tenant), Update case (assigned contractor) or Assign case (housing officer or manager).
- Given I try to open another user's notification, then I get "404 Not Found".

**Requirements:** FR-43, FR-44, NFR-02

### US-08: Manage my profile and alert settings
*As a logged-in user, I want to update my contact details and choose how I get updates, so that I am contacted in the way I prefer.*

**Priority:** Should have. Lets users control how they are contacted, which matters for privacy and email.

**Acceptance criteria**
- Given I open My profile, when I change my email and phone and press Save changes, then they are saved and I see "Saved."
- Given I enter an invalid email, then I see an error and nothing is saved.
- Given I switch off "Email me about updates", then I receive no notification emails.
- Given I switch off "Show alerts in the app", then I receive no in-app notifications.

**Requirements:** FR-39, FR-46, NFR-12

---

## 3. Tenant

### US-09: Report a repair
*As a tenant, I want to report a repair with a description and an urgency level, so that my landlord knows about the problem.*

**Priority:** Must have. Reporting a repair is the starting point of the whole system.

**Acceptance criteria**
- Given I am a tenant, when I fill in the description, choose Emergency, Significant or Routine and press Send report, then a case is created with status "Reported" and I see "Report sent".
- Given the description is empty or longer than 5,000 characters, then I see an error and the report is not sent.
- Given I am a Contractor, Housing Officer or Manager (and not Django staff), when I open Report a repair, then I get "403 Forbidden".
- The report submission is recorded in the audit log.

**Requirements:** FR-09, FR-10, FR-14, FR-17, FR-36

### US-10: Add a photo to my report
*As a tenant, I want to add a photo to my report, so that the problem is easier to understand.*

**Priority:** Should have. Photos help explain the problem, but a report works without one.

**Acceptance criteria**
- Given I attach a JPG, PNG or WebP image of 5 MB or less, when I send the report, then the photo is saved with it.
- Given the file is too big, too large in pixels or not a real image (even if renamed to .jpg), then I see an error and the report is not sent.
- A photo is optional. I can send a report without one.

**Requirements:** FR-09, FR-12

### US-11: Keep my photo private
*As a tenant, I want my repair photo to be private, so that my home and location are not shared with the wrong people.*

**Priority:** Must have. Once photos are stored, protecting tenants' privacy is a legal duty (UK GDPR).

**Acceptance criteria**
- Given I upload a photo, then location data (GPS) and other metadata are removed, and the original file name is not stored.
- Given another tenant tries to open my photo, then they get "403 Forbidden".
- Only I, the assigned contractor, housing officers, managers and staff can open it.

**Requirements:** FR-13, FR-48, FR-49, NFR-11

### US-12: See an emergency warning
*As a tenant reporting an emergency, I want to be told what to do first, so that I stay safe.*

**Priority:** Should have. Important safety advice for emergencies, but not part of the data workflow.

**Acceptance criteria**
- Given I choose "Emergency", then a warning appears telling me to leave the property and call 999 (or the gas emergency number) before sending the report.
- Given I choose another severity, then the warning is hidden.

**Requirements:** FR-11

### US-13: Get a deadline as soon as I report
*As a tenant, I want a repair deadline set as soon as I report, so that I know when the repair must be done.*

**Priority:** Must have. Deadlines are the core of a compliance tracker.

**Acceptance criteria**
- Given I send a report, then a deadline is calculated from the time I reported it, using the active rule set (England or Scotland) for my severity.
- Given no rule set is active, then the fallback rule is used (Emergency 1, Significant 5, Routine 10 working days).
- Working-day deadlines skip weekends and the bank holidays of the rule set's region.

**Requirements:** BR-01 to BR-06

### US-14: Be told my report was received
*As a tenant, I want confirmation that my report arrived, so that I know it will be dealt with.*

**Priority:** Should have. Reassures the tenant, but the report is saved even if this fails.

**Acceptance criteria**
- Given I send a report, then I receive a "Report received" notification (in the app and/or by email, following my settings).
- Given the notification fails, then my report is still saved and I still see the confirmation page.

**Requirements:** FR-15, FR-16, NFR-13

### US-15: Be told when my repair moves on
*As a tenant, I want to be told when my repair changes, so that I do not have to keep checking.*

**Priority:** Should have. Keeps the tenant informed without checking, but My reports also shows progress.

**Acceptance criteria**
- Given a contractor is assigned or changed, then I receive a "Contractor assigned" notification.
- Given the contractor starts or completes the work, then I receive a "Status updated" or "Repair completed" notification.
- Given my case is at risk or overdue, when the scheduled `send_alerts` command runs, then I receive a "Deadline approaching" or "Repair overdue" alert.
- Notifications follow my settings (in the app and/or by email), and each email has a link to my notifications page.

**Requirements:** FR-37, FR-38, FR-39, FR-40, FR-66

### US-16: Track my reports
*As a tenant, I want to follow each of my repairs from report to completion, so that I know what is happening.*

**Priority:** Must have. Tenants need to see the progress and deadline of their own repairs.

**Acceptance criteria**
- Given I open My reports, then I see only my own reports, newest first.
- For each report I see the progress steps (Reported, Contractor assigned, Work in progress, Completed), the deadline with a countdown in hours or working days, and the full history.
- The countdown shows "Due today", "Due now" or "Overdue" where relevant.

**Requirements:** FR-18, FR-19, FR-20

### US-17: Download my report as a PDF
*As a tenant, I want a PDF copy of my report, so that I can keep it or share it as evidence.*

**Priority:** Could have. A useful record for the tenant, but the same information is on My reports.

**Acceptance criteria**
- Given I press "Download a copy (PDF)" on my report, then a PDF downloads with the case details, my description and the history.
- Given I try to download another tenant's PDF, then I get "404 Not Found".

**Requirements:** FR-21, NFR-02

### US-18: Rate a completed repair
*As a tenant, I want to rate the repair when it is finished, so that I can give feedback on the work.*

**Priority:** Could have. Gives feedback on the service, but repairs are completed without it.

**Acceptance criteria**
- Given my repair is completed, when I choose 1 to 5 stars, optionally add a comment and press Send feedback, then my rating is saved and recorded in the history.
- Given my repair is not completed, then no rating is accepted.
- My comment can be up to 1,000 characters.

**Requirements:** FR-22, FR-23

### US-19: Save my visit details
*As a tenant, I want to save the best time to visit and an access note in my profile, so that my visit details are recorded.*

**Priority:** Could have. Optional information, and the system works without it.

**Acceptance criteria**
- Given I open My profile, then I can choose Morning, Afternoon or Any time, and write an access note of up to 500 characters.
- These two fields are only shown to tenants.
- **Limitation:** the details are saved, but they are only shown on the tenant's own profile page. The assigned contractor cannot see them anywhere in the app yet, even though the profile page says they help the contractor.

**Requirements:** FR-47

---

## 4. Contractor

### US-20: See the cases assigned to me
*As a contractor, I want a list of the repairs assigned to me, so that I know what work to do first.*

**Priority:** Must have. Contractors need to see their work to do it.

**Acceptance criteria**
- Given I open My cases, then I see only the cases assigned to me, soonest deadline first.
- Given a case is not assigned to me, then it is not in my list.

**Requirements:** FR-24

### US-21: Update the repair status
*As a contractor, I want to mark a repair as started and then completed, so that everyone can see the progress.*

**Priority:** Must have. Status updates are how progress and completion time are recorded.

**Acceptance criteria**
- Given my case is Assigned, then I can only choose In Progress. Given it is In Progress, then I can only choose Completed.
- When I mark it Completed, then the completion time is recorded, and the history says whether it was on time or late.
- Given I open a case not assigned to me, then I get "404 Not Found".
- Given a case is already completed, then no further change is offered.

**Requirements:** FR-25, FR-26, FR-27, FR-33, FR-34

### US-22: Be told when I get a job
*As a contractor, I want to be notified when a case is assigned to me, so that I can start on time.*

**Priority:** Should have. Helps contractors start on time, but the case also appears in My cases.

**Acceptance criteria**
- Given a housing officer assigns me to a case, then I receive a "Contractor assigned" notification (in the app and/or by email, following my settings).
- The email also gives the case severity and deadline.

**Requirements:** FR-37, FR-39

---

## 5. Housing Officer

### US-23: See all repair cases
*As a housing officer, I want to see every case, with late work highlighted, so that I can manage repairs.*

**Priority:** Must have. Housing officers need to see all cases to manage them.

**Acceptance criteria**
- Given I open All cases, then I see every case, soonest deadline first, with problem, urgency, status, contractor, deadline and alert.
- Overdue and at-risk cases are highlighted.
- Given I am a Tenant or Contractor, when I open All cases, then I get "403 Forbidden".

**Requirements:** FR-28, NFR-01

### US-24: Search the case list
*As a housing officer, I want to search the case list, so that I can find a case quickly.*

**Priority:** Could have. Saves time with many cases, but the list is already sorted by deadline.

**Acceptance criteria**
- Given I type into the search box (for example "lock" or a contractor's name), then only matching rows are shown.

**Requirements:** FR-29

### US-25: Assign a contractor
*As a housing officer, I want to assign a contractor to a new case, so that the repair gets done.*

**Priority:** Must have. Assigning a contractor is a required step in the repair workflow.

**Acceptance criteria**
- Given a case is Reported, when I choose a contractor and press Assign contractor, then the status becomes Assigned and the case appears in that contractor's My cases.
- Only active users in the Contractor group can be chosen. Any other user ID sent by hand is rejected.
- The assignment is recorded in the audit log, and the tenant and contractor are notified.

**Requirements:** FR-30, FR-34, FR-36, FR-37

### US-26: Reassign a contractor
*As a housing officer, I want to change the contractor on a case, so that work continues if the first contractor cannot do it.*

**Priority:** Should have. Needed when a contractor cannot do the work, but not on every case.

**Acceptance criteria**
- Given a case is Assigned or In Progress, when I choose a different contractor, then the case goes back to Assigned with the new contractor, and the change is recorded.
- Given a case is Completed, then I see "Cannot assign" and the contractor cannot be changed.
- Given two people change the same case at the same time, then the changes are applied one at a time, and each is checked against the latest status. For example, reassigning a case that has just been completed is rejected.

**Requirements:** FR-31, FR-32, FR-35

### US-27: Be told about new reports and progress
*As a housing officer, I want to be notified about new reports and progress, so that I can act without checking the list all the time.*

**Priority:** Should have. Helps officers react quickly, but new cases also appear in All cases.

**Acceptance criteria**
- Given a tenant sends a report, then I receive a "New repair report" notification.
- Given a contractor sets a case to In Progress or Completed, then I receive a "Status updated" or "Repair completed" notification.

**Requirements:** FR-15, FR-38

### US-28: Be alerted about late work
*As a housing officer, I want an alert when a case is at risk or overdue, so that I can stop deadlines being missed.*

**Priority:** Should have. Helps prevent missed deadlines, but depends on a scheduled task being set up.

**Acceptance criteria**
- Given the `send_alerts` command runs, when an open case is At risk or Overdue, then housing officers, managers, the tenant and the contractor are alerted.
- Each alert type is only sent once per case and person, even if the command runs many times.
- `--dry-run` lists the cases without sending anything.

**Requirements:** FR-66, FR-67, BR-10

---

## 6. Manager

A Manager can also do everything in US-23 to US-28, because Manager inherits from Housing Officer.

### US-29: Monitor compliance on a dashboard
*As a manager, I want a dashboard of deadlines and outcomes, so that I can see how well we meet repair deadlines.*

**Priority:** Must have. Monitoring compliance is the main purpose of the project.

**Acceptance criteria**
- Given I open the Compliance dashboard, then I see totals for all, completed, outstanding, overdue and at-risk cases, and the percentage completed on time.
- I see breakdowns by status, deadline outcome, severity and region, and a list of overdue and at-risk cases.
- I see which rule set is used for new reports, with a link to change it.
- Given I am not a Manager, then I get "403 Forbidden".

**Requirements:** FR-50, FR-51, FR-53, BR-10, BR-11

### US-30: Filter the dashboard
*As a manager, I want to filter the dashboard, so that I can look at one period, status, severity or region.*

**Priority:** Should have. Makes the dashboard more useful, but totals are shown without filters.

**Acceptance criteria**
- Given I set a reported date range, status, severity or region and press Apply, then the figures only include matching cases.
- Given "Reported from" is after "Reported to", then I see an error message.
- Reset clears all filters.

**Requirements:** FR-52

### US-31: Export a compliance report
*As a manager, I want to download the compliance data as a CSV file, so that I can use it in reports and spreadsheets.*

**Priority:** Should have. Lets managers report outside the system, but the dashboard shows the same data.

**Acceptance criteria**
- Given I press Download CSV, then I get a file with the same filters as the dashboard and 13 columns (case reference to description).
- The file opens correctly in Excel.
- Text starting with `=`, `+`, `-` or `@` is made safe, so it is not run as a formula.

**Requirements:** FR-54, FR-55, NFR-07

### US-32: View the deadline rules
*As a manager, I want to see each rule set and its rules, so that I understand how deadlines are set.*

**Priority:** Should have. Explains where deadlines come from, which supports trust and checking.

**Acceptance criteria**
- Given I open Compliance rules, then I see each rule set with its deadline per severity, what must be done, whether it is a legal requirement or demonstration only, and a link to the official source.
- I see the holiday calendar and at-risk thresholds of each rule set, and how many bank holidays each calendar holds.
- Given no rule set is active, then I see the fallback rule that applies.

**Requirements:** FR-56, FR-58, BR-05, BR-06

### US-33: Choose England or Scotland rules
*As a manager, I want to choose which country's rule set is active, so that deadlines follow the rules for the country where our homes are.*

**Priority:** Must have. Deadlines must use the right country's rules (England or Scotland).

**Acceptance criteria**
- Given I press "Use these rules" on a rule set, then it becomes active, the other rule set is switched off, and I see a confirmation message.
- New reports use the new rules. Existing cases keep the deadline they already have.
- Each rule shows whether it is linked to a legal source or is demonstration only. In both rule sets, Routine is demonstration only.
- Emergency and Significant rules link to their official source, and their notes explain the app's simplifications: for Significant, only the investigation deadline is tracked, and in Scotland the 1-working-day limit applies by law only to qualifying repairs.

**Requirements:** FR-56, FR-57, BR-07, BR-08

---

## 7. Administrator

### US-34: Create accounts and give roles
*As an administrator, I want to create user accounts and put them into role groups, so that only approved people can use the system with the right access.*

**Priority:** Must have. There is no self-registration, so this is the only way users get access.

**Acceptance criteria**
- Given I am a staff user in Django admin, then I can create, edit and deactivate accounts and add them to Tenant, Housing Officer, Contractor or Manager.
- The user list shows each user's roles and can be filtered by group, staff and active status.
- Passwords must pass Django's password checks.

**Requirements:** AR-01, AR-07, FR-59, NFR-04

### US-35: See system statistics
*As an administrator, I want statistics on the admin home page, so that I can see the state of all repairs.*

**Priority:** Could have. A helpful overview for staff, but the same data is available elsewhere.

**Acceptance criteria**
- Given I open Django admin, then I see totals, open and overdue cases, a chart of cases by status, new reports per day for the last 14 days, cases by urgency, overdue cases and the latest audit log entries.

**Requirements:** FR-60

### US-36: Manage cases and reports in admin
*As an administrator, I want to manage cases and reports in admin, so that I can fix problems.*

**Priority:** Should have. Lets staff fix mistakes, but the normal workflow runs without admin edits.

**Acceptance criteria**
- Given I open Cases, then I can search, filter and edit cases.
- Given I create a new case in admin without a deadline, then the deadline is calculated from the active rules.
- When I change a deadline by hand, then the change is recorded in the deadline history.
- I can mark selected cases as completed and export selected cases to CSV.
- Every change I make is recorded in the audit log.
- I can view and search reports, with a photo thumbnail.

**Requirements:** FR-61, FR-62, BR-09

### US-37: Manage rule sets and deadline rules
*As an administrator, I want to create and edit rule sets and their rules, so that deadlines can be updated when the law changes.*

**Priority:** Should have. Needed when deadline rules change, but two rule sets are already provided.

**Acceptance criteria**
- Given I open Rule sets, then I can add or edit a rule set with its region, at-risk thresholds and one rule per severity (unit, period, milestone, legal source, demonstration flag, notes).
- Only one rule set can be active at a time.

**Requirements:** FR-63, BR-07, NFR-15

### US-38: Manage bank holidays
*As an administrator, I want to manage bank holidays, so that working-day deadlines are correct.*

**Priority:** Should have. Working-day deadlines are only correct when bank holidays are up to date.

**Acceptance criteria**
- Given I open Bank holidays, then I can add, edit, filter by region and search holidays.
- The same date cannot be added twice for the same region.

**Requirements:** FR-64, NFR-15

### US-39: Import bank holidays from GOV.UK
*As an administrator, I want to import bank holidays from GOV.UK, so that I do not have to type them in.*

**Priority:** Could have. Saves typing, but holidays can also be added by hand in admin.

**Acceptance criteria**
- Given I run `python manage.py import_bank_holidays`, then England and Wales and Scotland holidays are downloaded and missing days are added.
- Given I use `--file`, then a saved copy of the GOV.UK JSON file is used instead.
- Existing holidays are never deleted.

**Requirements:** FR-69

### US-40: Check the audit log
*As an administrator, I want a read-only audit log, so that I can check who did what and when.*

**Priority:** Must have. A permanent record of actions is needed for accountability and compliance evidence.

**Acceptance criteria**
- Given I open the audit log, then I can search and filter entries by user and date.
- In Django admin, audit log and deadline history entries are read-only: there is no option to add, edit or delete them.

**Requirements:** FR-36, FR-65, NFR-16

### US-41: Retry failed emails
*As an administrator, I want failed notification emails to be sent again, so that users still get their updates after an email problem.*

**Priority:** Could have. Improves email reliability, but in-app notifications still work without it.

**Acceptance criteria**
- Given some emails failed, when `python manage.py retry_failed_notifications` runs, then those emails are sent again.
- Emails that were already sent are not sent again.
- `--limit` sets how many are retried (default 100, maximum 1,000).

**Requirements:** FR-41, FR-68, NFR-13

---

## 8. Security and quality

### US-42: Run the system safely in production
*As an administrator, I want the system to refuse unsafe production settings, so that a live system is not left open to attack.*

**Priority:** Must have. A live system must not run with unsafe settings.

**Acceptance criteria**
- Given DEBUG is off, when the secret key is missing, a placeholder or too weak, or the allowed hosts are missing or a wildcard, then the application does not start and shows the reason.
- Given DEBUG is off, then cookies are secure, HTTP is redirected to HTTPS and HSTS is used.
- Secrets (database password, secret key, email password) are read from environment variables or a `.env` file that is not committed to Git.
- These checks are verified by automated tests and by `check --deploy` in CI. This does not by itself prove that a live production deployment has been tested.

**Requirements:** NFR-08, NFR-09, NFR-10

### US-43: Check every change automatically
*As a member of the development team, I want every push and pull request to be checked automatically, so that we do not merge broken code.*

**Priority:** Should have. Catches mistakes before merging, but the system can run without CI.

**Acceptance criteria**
- Given I push code or open a pull request, then GitHub Actions runs the Django system check, the migration check, the migrations and all pytest tests against PostgreSQL 17.
- The same run checks the production settings with `check --deploy`.
- Given any step fails, then the run is marked as failed on GitHub.

**Requirements:** NFR-23, NFR-24

---

## Won't have (this time)

These features are **not** in the current system. They are listed only to show the scope clearly, as the MoSCoW method asks:

- Self-registration of new users (accounts are created by the Administrator).
- A password reset link on the login page.
- Login rate limiting or account lockout.
- Comments or messages between tenants and contractors.
- Showing the tenant's phone number, best time to visit and access note to the assigned contractor (they are saved but not displayed).
- A separate case detail page for tenants (they use My reports).
- A "case owner" housing officer (alerts go to every housing officer and manager).
- Northern Ireland rules and bank holidays.
- Built-in automatic scheduling of the alert and retry commands (an administrator must set them up, for example in Windows Task Scheduler).

## Notes

- Every story from US-01 to US-43 describes a feature that exists in the current code (implemented, not necessarily fully tested), and each one links to the requirement IDs in [REQUIREMENTS.md](REQUIREMENTS.md).
- The priorities are a proposal based on the purpose of the system. The team should confirm them.
- Some non-functional requirements (for example CSRF protection, platform and maintainability) have no user story of their own. They are checked by automated tests, the CI checks and code review instead.
- The accessibility features in NFR-29 exist in the code but have **not** been formally tested (no screen reader, keyboard-only or automated accessibility check).
