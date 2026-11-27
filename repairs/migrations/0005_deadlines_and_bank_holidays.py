# Stage 1 (Advanced deadline calculation).
# Written by hand: adds hourly/working-day deadlines, bank holiday calendars and
# deadline history. No existing rows are deleted; existing deadlines are copied
# into the new fields and into the deadline history.

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

UK_TZ = ZoneInfo('Europe/London')

# Copied from https://www.gov.uk/bank-holidays.json on 25 November 2026.
ENGLAND_AND_WALES_HOLIDAYS = [
    ('2025-01-01', "New Year's Day"),
    ('2025-04-18', 'Good Friday'),
    ('2025-04-21', 'Easter Monday'),
    ('2025-05-05', 'Early May bank holiday'),
    ('2025-05-26', 'Spring bank holiday'),
    ('2025-08-25', 'Summer bank holiday'),
    ('2025-12-25', 'Christmas Day'),
    ('2025-12-26', 'Boxing Day'),
    ('2026-01-01', "New Year's Day"),
    ('2026-04-03', 'Good Friday'),
    ('2026-04-06', 'Easter Monday'),
    ('2026-05-04', 'Early May bank holiday'),
    ('2026-05-25', 'Spring bank holiday'),
    ('2026-08-31', 'Summer bank holiday'),
    ('2026-12-25', 'Christmas Day'),
    ('2026-12-28', 'Boxing Day (substitute day)'),
    ('2027-01-01', "New Year's Day"),
    ('2027-03-26', 'Good Friday'),
    ('2027-03-29', 'Easter Monday'),
    ('2027-05-03', 'Early May bank holiday'),
    ('2027-05-31', 'Spring bank holiday'),
    ('2027-08-30', 'Summer bank holiday'),
    ('2027-12-27', 'Christmas Day (substitute day)'),
    ('2027-12-28', 'Boxing Day (substitute day)'),
]

SCOTLAND_HOLIDAYS = [
    ('2025-01-01', "New Year's Day"),
    ('2025-01-02', '2nd January'),
    ('2025-04-18', 'Good Friday'),
    ('2025-05-05', 'Early May bank holiday'),
    ('2025-05-26', 'Spring bank holiday'),
    ('2025-08-04', 'Summer bank holiday'),
    ('2025-12-01', "St Andrew's Day (substitute day)"),
    ('2025-12-25', 'Christmas Day'),
    ('2025-12-26', 'Boxing Day'),
    ('2026-01-01', "New Year's Day"),
    ('2026-01-02', '2nd January'),
    ('2026-04-03', 'Good Friday'),
    ('2026-05-04', 'Early May bank holiday'),
    ('2026-05-25', 'Spring bank holiday'),
    ('2026-06-15', 'World Cup bank holiday'),
    ('2026-08-03', 'Summer bank holiday'),
    ('2026-11-30', "St Andrew's Day"),
    ('2026-12-25', 'Christmas Day'),
    ('2026-12-28', 'Boxing Day (substitute day)'),
    ('2027-01-01', "New Year's Day"),
    ('2027-01-04', '2nd January (substitute day)'),
    ('2027-03-26', 'Good Friday'),
    ('2027-05-03', 'Early May bank holiday'),
    ('2027-05-31', 'Spring bank holiday'),
    ('2027-08-02', 'Summer bank holiday'),
    ('2027-11-30', "St Andrew's Day"),
    ('2027-12-27', 'Christmas Day (substitute day)'),
    ('2027-12-28', 'Boxing Day (substitute day)'),
    # Not a bank holiday, but the Scottish Secure Tenants (Right to Repair)
    # Regulations 2002 (SSI 2002/316), regulation 2, say it is not a working day.
    ('2025-12-24', 'Christmas Eve (not a working day under SSI 2002/316)'),
    ('2026-12-24', 'Christmas Eve (not a working day under SSI 2002/316)'),
    ('2027-12-24', 'Christmas Eve (not a working day under SSI 2002/316)'),
]


def add_bank_holidays(apps, schema_editor):
    BankHoliday = apps.get_model('repairs', 'BankHoliday')
    for region, rows in (('england-and-wales', ENGLAND_AND_WALES_HOLIDAYS),
                         ('scotland', SCOTLAND_HOLIDAYS)):
        for day, name in rows:
            BankHoliday.objects.get_or_create(
                date=date.fromisoformat(day), region=region, defaults={'name': name},
            )


def copy_existing_deadlines(apps, schema_editor):
    """Existing cases only have a due DATE: treat it as due by the end of that day."""
    Case = apps.get_model('repairs', 'Case')
    DeadlineHistory = apps.get_model('repairs', 'DeadlineHistory')
    for case in Case.objects.filter(deadline__isnull=False, deadline_at__isnull=True):
        case.deadline_at = datetime.combine(case.deadline, time(23, 59, 59), tzinfo=UK_TZ)
        case.rule_label = 'Deadline set before rule details were recorded'
        case.save(update_fields=['deadline_at', 'rule_label'])
        DeadlineHistory.objects.create(
            case=case,
            deadline_at=case.deadline_at,
            rule_label=case.rule_label,
            reason='Existing deadline copied by migration 0005',
        )


class Migration(migrations.Migration):

    dependencies = [
        ('repairs', '0004_case_feedback_case_rating_profile'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Keeps every existing value: only the column name changes.
        migrations.RenameField(
            model_name='deadlinerule',
            old_name='working_days',
            new_name='period',
        ),
        migrations.AddField(
            model_name='deadlinerule',
            name='unit',
            field=models.CharField(choices=[('working_days', 'Working days'), ('hours', 'Hours')], default='working_days', max_length=20),
        ),
        migrations.AddField(
            model_name='case',
            name='deadline_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='case',
            name='deadline_unit',
            field=models.CharField(blank=True, choices=[('working_days', 'Working days'), ('hours', 'Hours')], max_length=20),
        ),
        migrations.AddField(
            model_name='case',
            name='deadline_period',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='case',
            name='rule_label',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='case',
            name='rule_region',
            field=models.CharField(blank=True, choices=[('england-and-wales', 'England and Wales'), ('scotland', 'Scotland')], max_length=30),
        ),
        migrations.CreateModel(
            name='BankHoliday',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('region', models.CharField(choices=[('england-and-wales', 'England and Wales'), ('scotland', 'Scotland')], max_length=30)),
                ('name', models.CharField(max_length=100)),
            ],
            options={
                'ordering': ['date'],
                'constraints': [models.UniqueConstraint(fields=('date', 'region'), name='unique_holiday_per_region')],
            },
        ),
        migrations.CreateModel(
            name='DeadlineHistory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('deadline_at', models.DateTimeField()),
                ('rule_label', models.CharField(blank=True, max_length=200)),
                ('reason', models.CharField(max_length=200)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('case', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='deadline_history', to='repairs.case')),
                ('changed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name_plural': 'deadline history',
                'ordering': ['created_at'],
            },
        ),
        migrations.RunPython(add_bank_holidays, migrations.RunPython.noop),
        migrations.RunPython(copy_existing_deadlines, migrations.RunPython.noop),
    ]
