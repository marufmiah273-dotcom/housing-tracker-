# Product Backlog: Repair Compliance Tracker

The product backlog lists every user story with its MoSCoW priority, who built it, when it was delivered and its status. The full stories and acceptance criteria are in [USER_STORIES.md](../../requirements/USER_STORIES.md).

> **Honesty note.** This backlog was put together on 8 December 2026, **after** the software was finished. The team did not keep a written backlog during development. The owners, increments and commits below come from the real Git history ([DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md)). They are based on commit messages, so the team should confirm them.

| Item | Value |
|------|-------|
| Stories | 43 (all Done) |
| Must / Should / Could | 15 / 19 / 9 |
| Increments | 1: 7 to 14 Nov · 2: 27 Nov to 1 Dec · 3: 1 to 2 Dec · 4: 3 Dec |
| Stories without an identified commit | 9: US-02, US-04, US-05, US-12, US-24, US-26, US-35, US-36, US-40 |

## Backlog

| ID | User story | Role | Priority | Owner (from Git) | Increment | Status | Delivered in |
|----|-----------|------|----------|------------------|-----------|--------|--------------|
| US-01 | Log in | Visitor | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-02 | Read the terms and conditions | Visitor | Should | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-03 | Log out | Any logged-in user | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-04 | See my home page | Any logged-in user | Should | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-05 | Switch between light and dark mode | Any logged-in user | Could | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-06 | View my notifications | Any logged-in user | Should | Member 1 | 1 | Done | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3) |
| US-07 | Mark notifications as read and open the case | Any logged-in user | Could | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-08 | Manage my profile and alert settings | Any logged-in user | Should | Member 1 | 1 | Done | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3), [`cea9751`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/cea9751) |
| US-09 | Report a repair | Tenant | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-10 | Add a photo to my report | Tenant | Should | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-11 | Keep my photo private | Tenant | Must | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-12 | See an emergency warning | Tenant | Should | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-13 | Get a deadline as soon as I report | Tenant | Must | Member 1 (with Member 2) | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440), [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-14 | Be told my report was received | Tenant | Should | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-15 | Be told when my repair moves on | Tenant | Should | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b), [`9469055`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/9469055) |
| US-16 | Track my reports | Tenant | Must | Member 1 | 1 | Done | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3), [`cea9751`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/cea9751) |
| US-17 | Download my report as a PDF | Tenant | Could | Member 1 | 1 | Done | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3), [`cea9751`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/cea9751) |
| US-18 | Rate a completed repair | Tenant | Could | Member 1 | 1 | Done | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3) |
| US-19 | Save my visit details | Tenant | Could | Member 1 | 1 | Done | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3), [`cea9751`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/cea9751) |
| US-20 | See the cases assigned to me | Contractor | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440), [`3b2a2a8`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/3b2a2a8) |
| US-21 | Update the repair status | Contractor | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-22 | Be told when I get a job | Contractor | Should | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b), [`9469055`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/9469055) |
| US-23 | See all repair cases | Housing Officer | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-24 | Search the case list | Housing Officer | Could | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-25 | Assign a contractor | Housing Officer | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-26 | Reassign a contractor | Housing Officer | Should | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-27 | Be told about new reports and progress | Housing Officer | Should | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-28 | Be alerted about late work | Housing Officer | Should | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-29 | Monitor compliance on a dashboard | Manager | Must | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-30 | Filter the dashboard | Manager | Should | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-31 | Export a compliance report | Manager | Should | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea), [`1b04ae5`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/1b04ae5) |
| US-32 | View the deadline rules | Manager | Should | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-33 | Choose England or Scotland rules | Manager | Must | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-34 | Create accounts and give roles | Administrator | Must | Member 1 | 1 | Done | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) |
| US-35 | See system statistics | Administrator | Could | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-36 | Manage cases and reports in admin | Administrator | Should | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-37 | Manage rule sets and deadline rules | Administrator | Should | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-38 | Manage bank holidays | Administrator | Should | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-39 | Import bank holidays from GOV.UK | Administrator | Could | Member 2 | 2 | Done | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) |
| US-40 | Check the audit log | Administrator | Must | Confirm with team | ? | Done | Not identified from commit messages (confirm with team) |
| US-41 | Retry failed emails | Administrator | Could | Member 3 | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) |
| US-42 | Run the system safely in production | Security and quality | Must | Member 3 (with Member 1) | 2 | Done | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b), [`46ccebe`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/46ccebe), [`439a246`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/439a246), [`9e74a44`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/9e74a44) |
| US-43 | Check every change automatically | Security and quality | Should | Member 1 | 3 | Done | [`439a246`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/439a246) |

## Stories to confirm with the team

The commit messages do not show who built these stories, so the owner and increment are left blank. Ask the team, then update this table and the GitHub Issue:

- **US-02**: Read the terms and conditions
- **US-04**: See my home page
- **US-05**: Switch between light and dark mode
- **US-12**: See an emergency warning
- **US-24**: Search the case list
- **US-26**: Reassign a contractor
- **US-35**: See system statistics
- **US-36**: Manage cases and reports in admin
- **US-40**: Check the audit log

## GitHub Issues (task tracking)

[`create_github_issues.ps1`](create_github_issues.ps1) creates one GitHub Issue per story from the files in [`issues/`](issues/). Each issue gets its priority label and is closed with a comment that links to the delivering commit. See [HOW_TO_RUN.md](HOW_TO_RUN.md).
