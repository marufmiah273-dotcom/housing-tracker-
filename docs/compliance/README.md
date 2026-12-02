# Advanced Compliance and Deadline Management

This part of Housing Tracker calculates repair deadlines from England or Scotland
rules stored in the database, tracks whether each case is on track, at risk,
overdue, or completed on time or late, enforces the repair workflow, and
reports compliance on the manager dashboard and in a CSV download.

## How a deadline is calculated

1. A tenant submits a report. The time of submission is treated as the moment
   the landlord became aware of the problem.
2. `compliance.choose_rule()` takes the rule for the report's severity from
   the **active rule set**. If no rule set is active, a built-in fallback rule
   is used (1 / 5 / 10 working days; **demonstration only**).
3. `deadlines.calculate_deadline()` works out the due date and time:
   * **Hours**: real elapsed hours, including weekends and bank holidays
     (calculated in UTC so the hour is correct when the clocks change).
   * **Working days**: Monday to Friday, skipping the rule set's holiday calendar.
     Day 1 is the first working day after the report, and the case is due by
     23:59:59 UK time on the last working day.
4. The deadline and a copy of the rule used (unit, period, label, region and
   rule set) are saved on the case. A row is added to `DeadlineHistory`.
   Switching rule sets later never changes the deadlines of existing cases.

## Compliance states

| State | Meaning |
|---|---|
| On track | Open and not close to the deadline |
| At risk | Open, and the deadline is within the rule set's threshold (default: 2 working days, or 6 hours for hourly rules) |
| Overdue | Open, and the deadline has passed |
| Completed on time | `completed_at` is on or before the deadline |
| Completed late | `completed_at` is after the deadline |
| Completed (time not recorded) | Completed before completion times were stored. These cases are left out of the on-time percentage |

## Rule sets (seeded by migration 0006, inactive until a manager chooses one)

A manager switches between them on **Compliance rules**, at `/compliance/rules/`, or in admin.

### England: Awaab's Law (social housing)

Source: The Hazards in Social Housing (Prescribed Requirements) (England)
Regulations 2025, SI 2025/1042, in force 27 October 2025.
<https://www.legislation.gov.uk/uksi/2025/1042/made>

| Severity | Deadline | What must be done | Basis |
|---|---|---|---|
| Emergency | 24 hours | Investigate and complete relevant safety work | Reg. 5 (legal) |
| Significant | 10 working days | Complete the investigation | Reg. 6 (legal) |
| Routine | 20 working days | Complete the repair | **Demonstration only.** Awaab's Law sets no routine deadline |

* Working day (reg. 2): not a Saturday, Sunday, Christmas Day, Good Friday or
  England and Wales bank holiday.
* After a significant-hazard investigation, GOV.UK guidance requires a written
  summary within 3 working days and safety work within 5 working days. The app
  does **not** track these later steps as separate deadlines.
* Until 29 November 2026, "significant hazard" covers damp and mould only. From
  30 November 2026 (Phase 2) further hazards are included. The app does not
  decide whether a report is in scope; staff choose the severity.

### Scotland: Right to Repair and damp/mould rules

| Severity | Deadline | What must be done | Basis |
|---|---|---|---|
| Emergency | 1 working day | Complete the qualifying repair | SSI 2002/316 Schedule (legal **only for the listed qualifying repairs**; using it for every emergency report is a simplification) |
| Significant | 10 working days | Investigate the damp/mould report | Investigation and Commencement of Repair (Scotland) Regulations 2026, in force 6 October 2026 (legal, damp and mould reports) |
| Routine | 20 working days | Complete the repair | **Demonstration only** |

* Sources: <https://www.legislation.gov.uk/ssi/2002/316/made> and
  <https://www.gov.scot/publications/awaabs-law-guidance-landlords-scotland/pages/2/>
* Working day (SSI 2002/316 reg. 2): also excludes Christmas Eve, so the
  Scotland calendar includes 24 December. The Scottish Government guidance page
  for the 2026 Regulations does not define "working day". The app uses the
  2002 definition for both Scottish rules; check this against the 2026
  Regulations text.
* The 2026 rules also require a written summary within 3 working days,
  repairs to start within 5 working days, and (social landlords) completion
  within 20 working days of starting. Only the investigation deadline is tracked.

### Bank holidays

Migration 0005 loads 2025 to 2027 dates for England and Wales and for Scotland
from <https://www.gov.uk/bank-holidays.json>. This includes Scotland's
15 June 2026 World Cup bank holiday. Load later years with
`python manage.py import_bank_holidays` (downloads from GOV.UK) or
`--file bank-holidays.json`. After the last loaded date, working days skip
weekends only.

**This is a student project, not legal advice.** Rules were checked against the
official sources above on 25 November 2026 and should be re-checked before use.

## Repair workflow

```
reported -> assigned -> in_progress -> completed
               ^  |          |
               +--+ reassign +   (staff only; a completed case is final)
```

* Housing officers and managers assign and reassign. Only the assigned
  contractor can start or complete the work, and they cannot skip In Progress.
* Invalid changes are rejected (HTTP 400 with a message) and nothing is saved.
* Completing a case records `completed_at` and writes two audit log entries:
  the existing "Status changed to completed" (which also triggers
  notifications) and "Completed <time>: Completed on time/late".
* Django admin remains an audited superuser override.

## Where the code is

| File | Purpose |
|---|---|
| `repairs/deadlines.py` | Pure-Python date maths and states (no Django) |
| `repairs/compliance.py` | Rule selection, holidays, saving deadlines, dashboard stats, CSV rows |
| `repairs/workflow.py` | Allowed transitions, permissions, audit logging |
| `repairs/views.py` | `dashboard`, `compliance_csv`, `compliance_rules`, `activate_rule_set`, workflow in `case_assign`/`case_update` |
| `repairs/templates/dashboard.html`, `compliance_rules.html` | Manager pages |
| `repairs/migrations/0005`–`0007` | Schema and seed data |
| `repairs/management/commands/import_bank_holidays.py` | Load later bank holidays |
| `repairs/test_deadlines.py`, `repairs/test_compliance.py` | Automated tests |

## Known limitations

* Tenant pages (Home, My reports) and the admin home statistics still show
  date-only countdowns written before this feature. Staff pages, the dashboard
  and the CSV use the exact deadline.
* One deadline per case: later legal milestones are described in the rule notes,
  not tracked.
* The CSV "Demonstration-only rule" column reflects the rule's current flag in
  its rule set.

## Additional Integration and Final Verification — 2 December 2026

After the contributions of all three group members were merged, I performed additional integration testing and verification of the combined Repair Compliance Tracker.

My additional contributions included:

- Updating the local project from the GitHub main branch.
- Resolving PostgreSQL database authentication and configuration issues.
- Applying the four remaining database migrations.
- Running the complete suite of 162 automated tests successfully.
- Testing the complete repair lifecycle across the five user account types.
- Verifying the compliance dashboard, deadline calculations and CSV export.
- Testing notification delivery through the console backend, duplicate prevention and notification preferences.
- Performing manual role-based access and photograph permission checks.
- Improving the CSV column heading to distinguish the bank holiday calendar from the legal jurisdiction.
- Updating the corresponding CSV automated test and testing documentation.

Final regression testing returned 162 passed tests, zero failures and seven existing email deprecation warnings.

These activities represent additional integration and quality assurance work beyond my original Member 2 development responsibilities.