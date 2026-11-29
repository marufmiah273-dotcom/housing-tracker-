# Development Stages and Suggested Commits

The work is split into 8 stages. Each stage has a patch file in
`Member3_Stage_Patches.zip`. `00` is the earlier Member 3 work, which is needed
if your repository's `main` is still at the "Latest" ZIP version.

These patches are plain `git diff` files. They carry **no author or date**. When
you apply and commit them, the commits are yours, made at the real time. Don't
change commit dates, and don't claim any part was written on a different date.

| Patch | Suggested commit message | Files |
|---|---|---|
| `00_earlier_member3_work.patch` | `Add earlier Member 3 security and notification work` | Everything that differs between the Latest ZIP and the earlier Member 3 ZIP (settings, protected photos, delivery ledger, migrations 0008–0010, `test_member3.py`, docs) |
| `01_notification_models_services.patch` | `Add notification titles and case links; fix in-app delivery crash` | `models.py`, `migrations/0011_notification_title.py`, `notifications.py`, `my_reports.html` |
| `02_notifications_in_workflow.patch` | `Add notification history, mark read and open-case actions` | `views.py`, `urls.py`, `notifications.html`, `base.html`, `home.html` |
| `03_email_and_reminders.patch` | `Make notification failures safe; add send_alerts dry run and email link` | `signals.py`, `views.py`, `send_alerts.py`, `settings.py` (`SITE_URL`), `.env.example` |
| `04_role_permissions.patch` | `Require POST for feedback; only assign active contractors` | `views.py`, `forms.py` |
| `05_secure_photo_uploads.patch` | `Validate, re-encode and rename repair photos; harden photo responses` | `image_safety.py`, `forms.py`, `views.py` |
| `06_secure_configuration.patch` | `Add deployment settings, logging and CI deploy check` | `settings.py`, `.env.example`, `ci.yml` |
| `07_integration_security_tests.patch` | `Add Member 3 integration and security tests` | `test_member3_integration.py` |
| `08_documentation_deployment.patch` | `Add Member 3 documentation, verification scripts and deployment guide` | `docs/member3/`, `tools/`, `README.md`, `docs/WINDOWS_TASK_SCHEDULER.md`, `.gitignore` |

## Applying them (on the feature branch)

```powershell
git apply --check ..\patches\00_earlier_member3_work.patch   # dry run first
git apply ..\patches\00_earlier_member3_work.patch
git add -A
git commit -m "Add earlier Member 3 security and notification work"
# repeat for 01 ... 08, running the tests after 05 and after 07
```

If `git apply --check` fails, `main` is different from the Latest ZIP. In that
case, use the full-copy method in `GitHub_Guide.md` instead.

## Run tests as you go

After stages 01, 05 and 07, run:

```powershell
python manage.py makemigrations --check --dry-run
python -m pytest -q
```

Note which tests passed or failed at each point. That is real evidence of
iterative development for the report.
