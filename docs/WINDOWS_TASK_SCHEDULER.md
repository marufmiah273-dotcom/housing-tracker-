# Windows Task Scheduler: automatic repair deadline alerts

The `send_alerts` management command checks non-completed cases using the existing compliance calculations and creates at-risk or overdue notifications. It does not change deadlines or compliance rules. Email delivery uses the configured Django email backend. A failed email is marked `failed` and can be retried by the separate `retry_failed_notifications` task; already successful deliveries are not sent again.

## 1. Confirm the command works manually first

Open PowerShell in the project folder, activate the virtual environment, and run:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py send_alerts
```

Resolve any database or configuration errors before scheduling it. For email in development, the console backend prints messages in the terminal. For production, configure SMTP environment variables securely.

## 2. Create the scheduled task

1. Open **Start** and search for **Task Scheduler**.
2. Select **Create Task** (not Basic Task) and name it `Repair Tracker - Deadline Alerts`.
3. On **General**, choose the Windows account that has access to the project folder, its virtual environment, `.env` file and PostgreSQL database. Select **Run whether user is logged on or not** if unattended execution is required.
4. On **Triggers**, select **New**. Choose **Daily**, set a start time (for example, 08:00), tick **Repeat task every: 1 hour** for a duration of **Indefinitely**, and enable the task. Hourly runs matter because emergency repairs can have 24-hour deadlines and are "at risk" within 6 hours; a once-a-day check could miss that window. Running more often is safe: each case gets each alert only once per person.
5. On **Actions**, select **New** and configure:
   - **Program/script:** full path to the virtual-environment Python executable, for example `C:\Projects\housing-tracker\.venv\Scripts\python.exe`
   - **Add arguments:** `manage.py send_alerts`
   - **Start in:** project root, for example `C:\Projects\housing-tracker`
6. On **Conditions**, review power/network restrictions appropriate to the host. The machine must be running and able to reach PostgreSQL and the configured email server at the trigger time.
7. On **Settings**, enable **Run task as soon as possible after a scheduled start is missed** and configure a reasonable retry policy if available.
8. Save the task and enter the Windows account password if requested.

## 3. Schedule failed-email retries

Create a second task named `Repair Tracker - Retry Failed Emails` using the same Windows account and project folder. Use the same virtual-environment Python executable:

- **Program/script:** `C:\Projects\housing-tracker\.venv\Scripts\python.exe`
- **Add arguments:** `manage.py retry_failed_notifications --limit 100`
- **Start in:** `C:\Projects\housing-tracker`

Set this task to run shortly after the deadline-alert task (for example, 08:10). It retries failed messages for all event types, not just deadline alerts. Users who have since disabled email updates are skipped. The subject/body are stored with the failed delivery so the retry uses the original message. Protect the database and its backups because these payloads can contain repair details.

## 4. Verify operation

Right-click the task and choose **Run**. Check **Last Run Result** in Task Scheduler. A result of `0x0` indicates that the process exited successfully; it does not by itself prove that email reached a recipient. Verify both scheduled tasks independently. Check the Django command output, application logs and `NotificationDelivery` rows. For SMTP, verify the provider's delivery logs where available.

## 5. Optional output logging

To retain command output, set the Action arguments to:

```text
manage.py send_alerts >> logs\scheduled-alerts.log 2>&1
```

This redirection syntax requires launching `cmd.exe` rather than Python directly. Configure **Program/script** as `C:\Windows\System32\cmd.exe` and **Add arguments** as:

```text
/c ""C:\Projects\housing-tracker\.venv\Scripts\python.exe" manage.py send_alerts >> "C:\Projects\housing-tracker\logs\scheduled-alerts.log" 2>&1"
```

Create the `logs` folder first and restrict access to it. Do not log passwords, secret keys or full email contents.

## Important limitations

Task Scheduler is external to Django. The command runs automatically only after an administrator creates and enables this Windows task on a machine that remains available. The repository does not install or activate a scheduled task automatically.
