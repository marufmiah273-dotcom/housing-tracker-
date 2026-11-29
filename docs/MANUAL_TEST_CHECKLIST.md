# Member 3 manual verification checklist

Use test accounts and non-production data only.

## Access control

- [ ] Tenant A can view their own repair report and photo.
- [ ] Tenant A cannot view Tenant B's report photo or PDF by changing the URL ID.
- [ ] Contractor A can view a photo only when assigned to that case.
- [ ] Contractor A cannot view/update a case assigned to Contractor B.
- [ ] Housing Officer can access case management and assign a contractor.
- [ ] Housing Officer cannot access Manager-only dashboard/rules/export pages.
- [ ] Manager can access dashboard, compliance rules and CSV export.
- [ ] A non-staff user cannot access `/admin/`; a Django staff/superuser can.
- [ ] Unauthorised requests show the styled 403 page in production-like (`DEBUG=False`) mode.

## Uploads and downloads

- [ ] Upload a valid JPG, PNG or WebP image up to 5 MB.
- [ ] Attempt an image larger than 5 MB; form should reject it.
- [ ] Attempt a renamed text file such as `fake.jpg`; form should reject it.
- [ ] Confirm direct `/media/...` URLs are not served by Django's URL configuration.
- [ ] Confirm the tenant can download their own PDF and another tenant receives 404.

## Notifications

- [ ] Submit a repair and verify tenant confirmation plus staff heads-up.
- [ ] Assign a contractor and verify tenant and selected contractor are notified.
- [ ] Start work and verify tenant/staff notification.
- [ ] Complete work and verify tenant/staff notification.
- [ ] Turn off App alerts but leave Email updates on; confirm email only.
- [ ] Turn off Email updates but leave App alerts on; confirm in-app only.
- [ ] Turn both off; confirm no user-facing notification is delivered.
- [ ] Run `python manage.py send_alerts` twice; confirm the same case/type is not sent twice.
- [ ] Confirm an at-risk alert and a later overdue alert are treated as distinct alert types.

## Regression and deployment

- [ ] Run all existing deadline/compliance tests and compare results with the branch baseline.
- [ ] Confirm England and Scotland deadline calculations and dashboard totals are unchanged.
- [ ] Confirm light mode, dark mode and responsive layouts remain visually correct.
- [ ] Confirm admin table text is readable in both themes.
- [ ] Run Django checks, migration consistency check and complete test suite.
- [ ] Review `.env` exclusion with `git status --ignored`; never stage the real `.env`.
- [ ] Run `python manage.py check --deploy` with production-like settings and review all warnings.
