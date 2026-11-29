# Deployment Preparation Guide

**Status: the application is NOT deployed.** No hosting was bought and nothing
was published. The brief asks for a working artefact and a demonstration, not
a public deployment. You can demonstrate on your laptop. This guide explains
what a real deployment would need, so you can talk about it as a DevOps
consideration.

## 1. Readiness checklist

| Item | Ready? | Where |
|---|---|---|
| Secrets only in environment variables | ✔ | `config/settings.py`, `.env.example` |
| Refuses weak secret key / wildcard hosts when `DEBUG=False` | ✔ | `repairs/security.py` |
| HTTPS redirect, HSTS, secure cookies when `DEBUG=False` | ✔ | settings |
| CSRF trusted origins and proxy HTTPS header configurable | ✔ | `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_BEHIND_HTTPS_PROXY` |
| Static files collected to `STATIC_ROOT` | ✔ setting; needs a static server (e.g. WhiteNoise or the web server) | settings |
| Private media (photos) | ✔ served only via permission-checked view; storage must stay private | `report_photo` view |
| PostgreSQL | ✔ | `DB_*` variables |
| Automated tests + `check --deploy` in CI | ✔ configured, **not yet run** | `.github/workflows/ci.yml` |
| Production web server | ✘ needs adding (e.g. `waitress` on Windows or `gunicorn` on Linux) | — |
| Scheduler for alerts | Documented | `docs/WINDOWS_TASK_SCHEDULER.md` |
| Backups | ✘ hosting task | — |

## 2. Production environment variables

```text
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<new random value, 50+ characters>
DJANGO_ALLOWED_HOSTS=tracker.example.org
DJANGO_CSRF_TRUSTED_ORIGINS=https://tracker.example.org
DJANGO_BEHIND_HTTPS_PROXY=True        # only if the host's proxy sets X-Forwarded-Proto
SITE_URL=https://tracker.example.org
DB_NAME=... DB_USER=... DB_PASSWORD=... DB_HOST=... DB_PORT=5432
MEDIA_ROOT=<private folder, not served by the web server>
STATIC_ROOT=<folder served as /static/>
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=... EMAIL_PORT=587 EMAIL_USE_TLS=True
EMAIL_HOST_USER=... EMAIL_HOST_PASSWORD=<app password from the provider>
DEFAULT_FROM_EMAIL=noreply@your-domain
```

Store these in the hosting platform's secret settings, never in Git.

## 3. Release steps

```powershell
pip install -r requirements.txt
python manage.py check --deploy
python manage.py migrate --noinput         # back up the database first
python manage.py collectstatic --noinput
# start a production server, e.g. (after: pip install waitress)
waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
```

Put HTTPS in front (the hosting platform, IIS or nginx). Don't use
`runserver` in production.

## 4. Real email (optional)

1. Use a provider that gives SMTP credentials or an **app password** (not your normal password).
2. Set the `EMAIL_*` variables above.
3. Test: `python manage.py shell -c "from django.core.mail import send_mail; print(send_mail('Test','Body',None,['you@example.com']))"` should print `1`.
4. Only say email delivery works after you have actually received that email.

## 5. Scheduled jobs in production

* `python manage.py send_alerts` — every hour
* `python manage.py retry_failed_notifications --limit 100` — every hour, a few minutes later

On Windows use Task Scheduler (see the doc). On Linux use cron or the platform's
scheduler. If the system grew, a task queue (Celery + Redis) would replace this.

## 6. Data protection (UK GDPR)

The app stores names, emails, phone numbers, access notes and home-repair
photos. Before real use you would need: a privacy notice (the link in
`terms.html` is still a placeholder), a retention period for photos and
notifications, encrypted backups, and restricted admin accounts.
