# Development History: Repair Compliance Tracker

This document is built from the real Git history of the repository (`git log --all`, exported on 8 December 2026) and the list of branches. It shows who did what, when, how work was reviewed and merged, and which user stories each piece of work delivered.

| Item | Detail |
|------|--------|
| Repository | [`marufmiah273-dotcom/housing-tracker-`](https://github.com/marufmiah273-dotcom/housing-tracker-) |
| Period | 7 November 2026 to 3 December 2026 (about 4 weeks) |
| Commits | 20 in total (14 work commits and 6 merges: 5 pull request merges and 1 branch update) |
| Pull requests merged | 5: [#1](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/1), [#2](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/2), [#10](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/10), [#11](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/11) and [#12](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/12) |
| Related | [User stories](../requirements/USER_STORIES.md), [Requirements](../requirements/REQUIREMENTS.md), [Product backlog](backlog/BACKLOG.md) |

---

## 1. Team and roles

| Member | Git author name(s) | Main area |
|--------|-------------------|-----------|
| Member 1: Md. Maruf Miah | `Md. Maruf Miah`, `Md.Maruf Miah` | Project lead and integrator: project setup, data model, roles, workflow, main pages, tenant features, PDF export; reviewed and merged all pull requests |
| Member 2: ashik-hemal | `ashik-hemal` | Advanced compliance and deadline management: England and Scotland rules, bank holidays, compliance states, dashboard statistics, CSV report |
| Member 3: Tahmid Islam Rahin | `Tahmid Islam Rahin` | Notifications and email, security, secure photo uploads, tests and documentation |

`Md.Maruf Miah` (no space) appears on merges made through the GitHub website, and `Md. Maruf Miah` (with a space) on commits made on his PC. Both are the same person.

---

## 2. Way of working (Git workflow)

1. `main` held the working, integrated version of the system.
2. Each member worked on **their own branch**:

| Branch | Owner | Merged by |
|--------|-------|-----------|
| `ashik-compliance` | Member 2 | [Pull request #1](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/1) |
| `feature/member3-notifications-security` | Member 3 | [Pull request #2](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/2) |
| `final-improvements` | Member 2 | [Pull request #10](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/10) |
| `member1-final-improvements` | Member 1 | [Pull request #11](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/11) |
| `member3-final-improvements` | Member 3 | [Pull request #12](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/12) |

3. When a piece of work was ready, the member opened a **pull request**. Member 1 reviewed it and merged it into `main`.
4. Before the last merge, Member 3 merged the latest `main` into his branch and checked the combined code (`8ad8ae8`, "Merge main into Member 3 branch and verify integrated changes"). This reduced the risk of breaking `main`.
5. GitHub Actions ran the automated checks and tests on every push and pull request (`.github/workflows/ci.yml`).

---

## 3. Timeline

The work was delivered in four increments. Each one added working features to `main`.

### Increment 1: first working system (7 to 14 November)

| Date | Commit | Author | Work | User stories |
|------|--------|--------|------|--------------|
| 7 Nov | [`d7a2440`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/d7a2440) | Member 1 | First working version: roles, workflow, alerts, deadline rules and tests | US-01, US-03, US-09, US-13, US-20, US-21, US-23, US-25, US-34 |
| 14 Nov | [`06f6ea3`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/06f6ea3) | Member 1 | Notifications (first version), tenant features, profile and PDF export | US-06, US-08, US-16, US-17, US-18, US-19 |

### Increment 2: compliance and notifications (27 November to 1 December)

| Date | Commit | Author | Work | User stories |
|------|--------|--------|------|--------------|
| 27 Nov | [`100b9ea`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/100b9ea) | Member 2 | Advanced compliance and deadline management | US-13, US-29 to US-33, US-37 to US-39 |
| 27 Nov | [`7b50562`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/7b50562) | Member 1 | Reviewed and merged **[pull request #1](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/1)** | |
| 29 Nov | [`8dc869b`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8dc869b) | Member 3 | Notifications, email, security, secure photo uploads, tests and docs (160 tests passing) | US-07, US-10, US-11, US-14, US-15, US-22, US-27, US-28, US-41, US-42 |
| 29 Nov | [`e3da9b9`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/e3da9b9) | Member 3 | Final test results and AI use reflection | |
| 1 Dec | [`2bb09f8`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/2bb09f8) | Member 1 | Reviewed and merged **[pull request #2](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/2)** | |

### Increment 3: improvements by each member (1 to 2 December)

| Date | Commit | Author | Work | User stories |
|------|--------|--------|------|--------------|
| 1 Dec | [`3b2a2a8`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/3b2a2a8) | Member 1 | Hourly deadline time on My cases, sorting by exact deadline, English comments | US-20 |
| 1 Dec | [`4164a91`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/4164a91) | Member 1 | Dark theme for the admin login page | (design only) |
| 1 Dec | [`4f1f773`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/4f1f773) | Member 1 | Member 1 contribution document | |
| 2 Dec | [`1b04ae5`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/1b04ae5) | Member 2 | Clearer CSV calendar label and final integration testing notes | US-31 |
| 2 Dec | [`694f9c5`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/694f9c5) | Member 1 | Reviewed and merged **[pull request #10](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/10)** | |
| 2 Dec | [`cea9751`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/cea9751) | Member 1 | PDF deadlines, tenant countdowns and role-specific profiles | US-08, US-16, US-17, US-19 |
| 2 Dec | [`46ccebe`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/46ccebe) | Member 1 | Moved Django email settings to `MAILERS` | US-42 |
| 2 Dec | [`439a246`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/439a246) | Member 1 | Fixed the production email backend and documented CI checks | US-42, US-43 |
| 2 Dec | [`9fe1ec5`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/9fe1ec5) | Member 1 | Reviewed and merged **[pull request #11](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/11)** | |

### Increment 4: final integration (3 December)

| Date | Commit | Author | Work | User stories |
|------|--------|--------|------|--------------|
| 3 Dec | [`9469055`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/9469055) | Member 3 | Better deadline formatting in notifications; email settings updated | US-15, US-22 |
| 3 Dec | [`9e74a44`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/9e74a44) | Member 3 | SMTP backend used in the deployment check | US-42 |
| 3 Dec | [`8ad8ae8`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/8ad8ae8) | Member 3 | Merged `main` into the Member 3 branch and checked the combined code | |
| 3 Dec | [`e9d068c`](https://github.com/marufmiah273-dotcom/housing-tracker-/commit/e9d068c) | Member 1 | Reviewed and merged **[pull request #12](https://github.com/marufmiah273-dotcom/housing-tracker-/pull/12)** (final version) | |

The user story links are based on the commit messages. The team should confirm them. Each commit ID links to the commit on GitHub, so it can be checked.

---

## 4. Contribution summary

| Member | Work commits | Merges | Total |
|--------|-------------|--------|-------|
| Member 1 | 8 | 5 pull request merges | 13 |
| Member 2 | 2 | 0 | 2 |
| Member 3 | 4 | 1 (`main` into own branch) | 5 |
| **Total** | **14** | **6** | **20** |

The number of commits does **not** show the size of each person's work. Member 2 and Member 3 made a few large commits (for example `100b9ea` and `8dc869b`), while Member 1 made more, smaller commits.

---

## 5. What this evidence shows, and what it does not

**It shows:**
- A clear feature branch and pull request workflow, with every member's work reviewed and merged by one integrator.
- Working software delivered in four increments, with features added on top of a working base.
- Integration testing before the final merge, and automated CI checks on every push.

**It does not show (limitations):**
- **No formal sprints.** The Git history alone does not prove fixed sprint lengths, sprint planning or retrospectives.
- **Large commits.** Some commits contain several days of work, so the step-by-step progress inside them is not visible.
- **Work was uneven over time.** There was a gap between 14 and 27 November, and most commits were made in the last week (27 November to 3 December).
- **Pull request numbers #3 to #9 are missing from the history.** GitHub numbers issues and pull requests in one shared list, so these may be **issues** or pull requests that were closed without merging. Check them on GitHub: they could be useful extra evidence of planning.
- Task tracking (a Kanban board or GitHub Issues) is not stored in Git, so it must be shown separately with screenshots.
