# GitHub Guide: getting Member 3's work into the repository

Nothing has been pushed, merged or changed on GitHub. Every step below is
yours to run.

Repository: `https://github.com/marufmiah273-dotcom/housing-tracker-`
Local folder: `C:\Users\User\housing-tracker-`

## 1. Before you start: check teammates' branches

```powershell
cd C:\Users\User\housing-tracker-
git fetch --all
git branch -a
git log --oneline origin/main -5
git diff --stat origin/main origin/ashik-compliance
```

If `ashik-compliance` has changes that are not in `main`, ask Member 2
whether it should be merged first. If it changes `deadlines.py`,
`compliance.py` or `workflow.py`, merge it **before** this branch so the
Member 3 tests run against Member 2's final code.

## 2. Create the feature branch from the latest `main`

```powershell
git switch main
git pull origin main
git switch -c feature/member3-notifications-security
```

## 3. Add the work: choose ONE method

### Method A: stage patches (gives 9 clear commits)

Extract `Member3_Stage_Patches.zip` to `C:\Users\User\patches`, then for each
patch in number order:

```powershell
git apply --check C:\Users\User\patches\01_notification_models_services.patch
git apply C:\Users\User\patches\01_notification_models_services.patch
git status
git add -A
git commit -m "Add notification titles and case links; fix in-app delivery crash"
```

Start with `00_...` **only if** `main` doesn't already contain the earlier
Member 3 work (check: does `repairs/security.py` exist? If not, apply `00`).
The commit messages are in `Development_Stages.md`.

### Method B: copy the full project (if a patch won't apply)

Extract `Housing_Tracker_Member3_Final.zip` to
`C:\Users\User\OneDrive\Desktop\Housing_Tracker_Member3_Final`, then:

```powershell
robocopy "C:\Users\User\OneDrive\Desktop\Housing_Tracker_Member3_Final" "C:\Users\User\housing-tracker-" /E /XD .git venv .venv __pycache__ media /XF .env
git status
git diff --stat
```

`robocopy` adds and overwrites files but never deletes. Review `git diff`, then
commit in logical groups using the file lists in `Development_Stages.md`
(`git add <files>` then `git commit -m "..."`).

## 4. Check before every push

```powershell
git status            # .env, venv, media must NOT be listed
python -m pytest -q
```

## 5. Push the branch and open a pull request

```powershell
git push -u origin feature/member3-notifications-security
```

On GitHub: **Pull requests → New pull request**, base `main` ← compare
`feature/member3-notifications-security`. Paste the description below and
request a review from both teammates.

### Pull request description (edit the test results to your real ones)

```markdown
## Member 3: notifications, email, security, secure photos, configuration

### What this adds
- Notification history with titles, unread filter, pages, "Mark as read", "Mark all as read" and "View case" links per role
- Fix: in-app notifications crashed (NotificationDelivery.DoesNotExist) because the ledger row was never created
- Email for repair events and deadline warnings via Django's email framework (console backend locally); failures are logged, stored and retryable
- `send_alerts --dry-run`; uses Member 2's `compliance.case_state()`; one failing case no longer stops the run
- Notification failures can no longer undo a status change or break report submission
- Photos: real-content check (JPEG/PNG/WebP only), 5 MB and 25 MP limits, re-encoded to remove GPS/EXIF, random file names, sandboxed responses
- POST-only feedback; only active contractors can be assigned
- Settings: SITE_URL, STATIC_ROOT, CSRF_TRUSTED_ORIGINS, proxy HTTPS option, logging; CI runs `check --deploy`
- 39 new integration/security tests; documentation in `docs/member3/`

### Database
New migration `0011_notification_title` (adds a blank-by-default column; no data changed).

### Not changed
Deadline calculation, rule sets, workflow transitions, role names, page design. No new dependencies.

### How I tested
<!-- Paste your REAL results, e.g. from docs/member3/evidence/verification_*.txt -->
- `python manage.py check`: ...
- `python manage.py makemigrations --check --dry-run`: ...
- `python -m pytest -q`: ... passed, ... failed

### AI assistance
Drafted with an AI assistant and reviewed and tested by me. See `docs/member3/AI_Assistance_Disclosure.md`.

### Please review
- [ ] `repairs/notifications.py` and `repairs/views.py` (notification views)
- [ ] `repairs/image_safety.py` and `repairs/forms.py`
- [ ] Log in as each role and try the steps in `docs/member3/Demonstration_Guide.md`
```

## 6. How teammates review

1. On the PR, open **Files changed**. Leave comments on specific lines (that counts as code-review evidence for the brief).
2. Check out the branch locally and test:
   ```powershell
   git fetch origin
   git switch feature/member3-notifications-security
   pip install -r requirements.txt
   python manage.py migrate
   python -m pytest -q
   python manage.py runserver
   ```
3. Each reviewer clicks **Review changes → Approve** or **Request changes**.
4. Fix any requested changes with new commits on the same branch (never force-push over others' work).
5. When CI is green and approved, use **Merge pull request** on GitHub.

## 7. After merging

Tell teammates to update their branches:

```powershell
git switch <their-branch>
git pull origin main
```

Their "Create an account" work will probably touch `views.py`, `urls.py` and
`base.html`. Conflicts in those files are normal: keep both sides' new code,
then rerun the tests.

## 8. Evidence for the brief

The brief marks repository workflow, meaningful commits, branching and code
review. Use issues on GitHub Projects for each stage, link them in commits
(`Closes #12`), and keep the PR conversation. Commit `docs/member3/evidence/`
after running `tools/verify_member3.ps1`.
