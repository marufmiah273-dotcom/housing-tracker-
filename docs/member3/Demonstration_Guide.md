# Demonstration Guide (Member 3 part, about 4 minutes)

The group presentation is 15 minutes, so plan about 4 minutes for Member 3.
Practise it at least twice, **after** the tests pass on your laptop.

## Before the demo

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py runserver
```

* Users: `tenant1` (Tenant), `officer1` (Housing Officer), `contractor1` (Contractor), `manager1` (Manager), each with an email address.
* Open two browsers (e.g. Edge and an Edge InPrivate window) so you can be logged in as two people at once.
* Keep the `runserver` terminal visible, because emails appear there.
* Have a small `.png` photo ready, plus a text file renamed to `fake.jpg`.
* Have a second terminal ready in the project folder with the venv active.

## Script

**1. Introduce (20 s)**
"I was responsible for notifications, email, security and role-based access,
secure photo uploads, configuration, and integration testing."

**2. Report with a photo (40 s)** — as `tenant1`
* Report a repair, choose Emergency, attach the PNG, submit.
* Point to the terminal: "This is the email. Locally Django prints it instead of sending it."
* Try `fake.jpg`: "It's rejected. I check the real file content with Pillow, not the name."

**3. Notifications (40 s)** — as `officer1`
* Show the red unread counter → open Notifications → "New repair report".
* Click **View case** → it opens the assign page. "The link depends on the role, and the page still checks permissions."
* Assign `contractor1`.

**4. Contractor and tenant updates (40 s)** — as `contractor1`
* Notification "Contractor assigned" → View case → set **In progress**, then **Completed**.
* Switch to `tenant1`: show "Status updated" and "Repair completed", then **Mark all as read**: the counter disappears.

**5. Security (50 s)**
* As `tenant1`, type `/cases/` → **403**. Type `/dashboard/` → 403.
* As `contractor1`, change the number in `/my-cases/<id>/update/` to another case → **404**.
* Log out, open `/notifications/` → sent to the login page.
* "Every check happens on the server. The menu only hides links."

**6. Deadline reminders (30 s)** — second terminal
```powershell
python manage.py send_alerts --dry-run
python manage.py send_alerts
python manage.py send_alerts
```
"It uses Member 2's deadline engine. Running it twice doesn't duplicate alerts,
because of a unique database constraint. Task Scheduler runs it every hour."

**7. Tests (20 s)**
```powershell
python -m pytest repairs/test_member3_integration.py -q
```
Show the real result. (If something fails, say so honestly and explain the fix.)

## Back-up plan

If something breaks live, show the test output and the code instead:
`notifications.py` → `notify_user`, `views.py` → `_own_notification`,
`image_safety.py` → `clean_image`.

## Likely questions

See `Member3_Contribution.md`, section 10, which has answers based on the actual code.
