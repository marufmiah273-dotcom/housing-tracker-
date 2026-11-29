# Security Report

Scope: the whole `repairs` app and `config` settings, reviewed by reading the
code on 27 November 2026. This was a code review, not a penetration test, and
the app was not running during the review.

## 1. Roles

Roles are Django **groups**: `Tenant`, `Housing Officer`, `Contractor`,
`Manager`. "Admin" means a Django staff/superuser account. The role names and
access rules already used by Members 1 and 2 were kept unchanged.

## 2. Access-control matrix (enforced in `repairs/views.py`)

| Page / action | Anonymous | Tenant | Contractor | Officer | Manager |
|---|---|---|---|---|---|
| Report a repair, My reports | login | ✔ own | ✘ 403 | ✘ 403 | ✘ 403 |
| Own report PDF / rate own repair | login | ✔ own (other → 404) | 404 | 404 | 404 |
| Photo of a report | login | ✔ own | ✔ if assigned | ✔ | ✔ |
| All cases, assign contractor | login | ✘ 403 | ✘ 403 | ✔ | ✔ |
| My cases, update status | login | ✘ 403 | ✔ assigned only (other → 404) | ✘ 403 | ✘ 403 |
| Dashboard, CSV export, rule sets | login | ✘ 403 | ✘ 403 | ✘ 403 | ✔ |
| Notifications | login | ✔ own only (other → 404) | same | same | same |

✔ = allowed, ✘ = refused, login = redirected to the login page.
Every row is covered by an automated test (`test_member3.py`,
`test_member3_integration.py`, `tests.py`).

## 3. Checklist from the brief

| Requirement | Result | Evidence |
|---|---|---|
| Tenants can't access other tenants' cases | ✔ Lookups include `report__tenant=request.user` | `test_tenant_cannot_rate_another_tenants_repair`, `test_tenant_cannot_read_another_tenants_reports`, PDF and photo tests |
| Contractors can't access unassigned cases | ✔ `contractor=request.user` in lookups; workflow checks too | `test_contractor_cannot_post_status_for_someone_elses_case` |
| Officers can't do manager/admin operations | ✔ Manager-only checks; Django admin needs staff + model permissions | `test_housing_officer_cannot_use_manager_pages` |
| Managers only see appropriate reports | ✔ Manager pages show compliance data. Contact details (phone, access notes) are shown only on each user's own profile page. | `test_csv_export_is_manager_only` |
| Anonymous users blocked | ✔ `@login_required` everywhere except login and terms | `test_anonymous_users_are_sent_to_login` (14 URLs) |
| Notifications for their recipients only | ✔ Filtered by `user=request.user` | `test_another_users_notification_gives_404_and_is_unchanged` |
| CSV export restricted | ✔ Manager only | `test_csv_export_is_manager_only` |
| Checks on the server | ✔ Templates only hide links; views enforce | All of the above |
| URL manipulation | ✔ Owner in every lookup; ids of others give 404 | as above |
| Correct HTTP methods + CSRF | ✔ `@require_POST` on every data-changing view; CSRF middleware on | `test_mark_read_and_open_reject_get_requests`, `test_mark_read_without_csrf_token_is_refused`, `test_feedback_needs_post`, `test_activating_a_rule_set_needs_post` |

## 4. Findings and fixes (this stage)

| # | Finding | Risk | Fix |
|---|---|---|---|
| S1 | Notifications page marked all items read on GET | Data changed by a link or pre-fetch | Viewing is now read-only. POST buttons with CSRF mark items read. |
| S2 | Tenant feedback view accepted GET | Low | `@require_POST` |
| S3 | Inactive contractor accounts could be assigned | A disabled account keeps receiving case data | Dropdown limited to `is_active=True` |
| S4 | Photos kept EXIF metadata, **including GPS location** | Personal data exposure (UK GDPR) | Photos are re-encoded and metadata removed |
| S5 | Stored file name came from the user | Leaks personal info; awkward names | Random UUID file name |
| S6 | No pixel-count limit | Memory exhaustion (denial of service) | 25-megapixel limit |
| S7 | Photo response could be shown inline whatever its type | Stored XSS if a non-image ever got into media | Only allow-listed image types shown inline, plus `CSP: sandbox` and `nosniff` |
| S8 | Notification errors could roll back workflow changes or show an error after saving | Integrity / availability | Errors caught and logged |
| S9 | No `CSRF_TRUSTED_ORIGINS` / proxy HTTPS setting | HTTPS deployment would reject forms or loop | Environment-controlled settings added |
| S10 | **Old secret key is in Git history** (from the Latest ZIP's `settings.py`) | Anyone with repo access could forge sessions on a server using that key | **Never use that key.** Generate a new one in `.env`. Code now reads only the environment. |

## 5. Protections that were already there (kept)

* Settings refuse a weak or placeholder `DJANGO_SECRET_KEY` and wildcard `ALLOWED_HOSTS` when `DEBUG` is off (`repairs/security.py`).
* Secure, HttpOnly cookies; HTTPS redirect and HSTS when `DEBUG` is off; `X-Frame-Options: DENY`; `nosniff`.
* Django password validators (length, common, numeric, similarity).
* Upload size limits (`FILE_UPLOAD_MAX_MEMORY_SIZE`, `DATA_UPLOAD_MAX_MEMORY_SIZE`).
* Public `/media/` route removed. Photos and PDFs are served with `Cache-Control: private, no-store`.
* CSV formula-injection protection (`compliance.safe_csv_value`).
* Audit log for every case change; admin inlines are read-only.
* Status changes lock the case row (`select_for_update`), so two people can't apply conflicting updates.
* Templates escape all output; `format_html` is used in admin.

## 6. Photo upload controls

| Control | How |
|---|---|
| Allowed formats | JPEG, PNG, WebP, decided by **Pillow reading the content** |
| Size limit | 5 MB (`MAX_PHOTO_BYTES`), plus a 25 MP pixel limit |
| Real content check | `Image.open()` + `verify()`, then a full decode and re-save |
| Not trusting extension/MIME | Extension and browser type are only a first filter; the format Pillow detects decides |
| Executable/malicious files | HTML, SVG, PHP, EXE, GIF and broken files are rejected (22 standalone checks passed) |
| Safe names | `uuid4().hex` + correct extension |
| Private access | `report_photo` view with role checks; no public media URL |

**Still needed in production:** keep `MEDIA_ROOT` outside any folder the web
server serves publicly; back it up; or use private cloud storage (e.g. S3 with
private ACL via `django-storages`). Large-scale deployments should also scan
uploads with an antivirus service.

## 7. Remaining risks (not fixed)

See `Known_Issues.md`. Main ones: no login rate limiting or account lockout; no
two-factor authentication; uploads not virus-scanned; Django admin permissions
for staff groups depend on how admins set them up; no privacy notice link yet
(`terms.html` has a placeholder).
