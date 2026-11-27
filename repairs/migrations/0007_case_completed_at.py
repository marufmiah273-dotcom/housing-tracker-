# Stage 3 (Repair workflow validation).
# Written by hand. Adds the completion time. For cases that were already
# completed, the time is copied from the audit log entry
# "Status changed to completed" when one exists; otherwise it stays empty
# (shown as "Completed (time not recorded)") rather than being guessed.

from django.db import migrations, models


def copy_completion_times(apps, schema_editor):
    Case = apps.get_model('repairs', 'Case')
    AuditLog = apps.get_model('repairs', 'AuditLog')
    for case in Case.objects.filter(status='completed', completed_at__isnull=True):
        entry = (
            AuditLog.objects
            .filter(case=case, action__startswith='Status changed to completed')
            .order_by('-timestamp')
            .first()
        )
        if entry is not None:
            case.completed_at = entry.timestamp
            case.save(update_fields=['completed_at'])


class Migration(migrations.Migration):

    dependencies = [
        ('repairs', '0006_england_scotland_rule_sets'),
    ]

    operations = [
        migrations.AddField(
            model_name='case',
            name='completed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(copy_completion_times, migrations.RunPython.noop),
    ]
