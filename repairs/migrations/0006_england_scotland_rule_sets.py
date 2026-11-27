# Stage 2 (England and Scotland compliance rules).
# Written by hand. Adds region and legal-source details to rule sets and adds
# two ready-made rule sets. They are created INACTIVE so nothing changes until
# a manager chooses one; existing rule sets and rules are never changed.

import django.db.models.deletion
from django.db import migrations, models

ENGLAND_SOURCE = 'https://www.legislation.gov.uk/uksi/2025/1042/made'
ENGLAND_GUIDANCE = (
    'https://www.gov.uk/government/publications/awaabs-law-phase-2-guidance-'
    'for-social-housing-landlords/awaabs-law-phase-2-guidance-for-social-landlords'
)
SCOTLAND_RTR_SOURCE = 'https://www.legislation.gov.uk/ssi/2002/316/made'
SCOTLAND_DAMP_SOURCE = 'https://www.gov.scot/publications/awaabs-law-guidance-landlords-scotland/pages/2/'

RULE_SETS = [
    {
        'name': "England - Awaab's Law (social housing)",
        'region': 'england-and-wales',
        'description': (
            'The Hazards in Social Housing (Prescribed Requirements) (England) '
            'Regulations 2025 (SI 2025/1042), in force 27 October 2025. Applies to '
            'social housing landlords in England. Working days exclude weekends, '
            'Christmas Day, Good Friday and England and Wales bank holidays (reg. 2).'
        ),
        'rules': [
            {
                'severity': 'emergency', 'unit': 'hours', 'period': 24,
                'milestone': 'Investigate the hazard and complete the relevant safety work (make safe)',
                'legal_source': ENGLAND_SOURCE, 'is_demonstration': False,
                'notes': (
                    'Regulation 5: the emergency action period is 24 hours, starting when the '
                    'landlord has reasonable grounds to believe there is an emergency hazard.'
                ),
            },
            {
                'severity': 'significant', 'unit': 'working_days', 'period': 10,
                'milestone': 'Complete the investigation of the hazard',
                'legal_source': ENGLAND_SOURCE, 'is_demonstration': False,
                'notes': (
                    'Regulation 6: standard investigation within 10 working days, starting the '
                    'day after the landlord becomes aware. GOV.UK guidance then requires a '
                    'written summary within 3 working days and relevant safety work within 5 '
                    'working days of the investigation; this app tracks the investigation '
                    'deadline only. Until 29 November 2026 "significant hazard" means damp and '
                    'mould only; from 30 November 2026 (Phase 2) more hazards are included. '
                    'Guidance: ' + ENGLAND_GUIDANCE
                ),
            },
            {
                'severity': 'routine', 'unit': 'working_days', 'period': 20,
                'milestone': 'Complete the repair (example landlord policy)',
                'legal_source': '', 'is_demonstration': True,
                'notes': (
                    "DEMONSTRATION ONLY. Awaab's Law sets no deadline for routine repairs. "
                    '20 working days is an example landlord policy, not a legal requirement.'
                ),
            },
        ],
    },
    {
        'name': 'Scotland - Right to Repair and damp/mould rules',
        'region': 'scotland',
        'description': (
            'The Scottish Secure Tenants (Right to Repair) Regulations 2002 (SSI 2002/316) '
            'and the Investigation and Commencement of Repair (Scotland) Regulations 2026 '
            '(in force 6 October 2026). Working days exclude weekends, Christmas Eve, '
            'Christmas Day, Good Friday and Scottish bank holidays (SSI 2002/316 reg. 2).'
        ),
        'rules': [
            {
                'severity': 'emergency', 'unit': 'working_days', 'period': 1,
                'milestone': 'Complete the qualifying repair',
                'legal_source': SCOTLAND_RTR_SOURCE, 'is_demonstration': False,
                'notes': (
                    'SSI 2002/316 Schedule: urgent defects such as loss of water supply, '
                    'significant leaks or loss of electric power have a maximum period of 1 '
                    'working day, starting on the first working day after notification. This '
                    'is a legal limit only for qualifying repairs listed in the Schedule; '
                    'applying it to every "emergency" report is a simplification made by this app.'
                ),
            },
            {
                'severity': 'significant', 'unit': 'working_days', 'period': 10,
                'milestone': 'Investigate the report of damp or mould',
                'legal_source': SCOTLAND_DAMP_SOURCE, 'is_demonstration': False,
                'notes': (
                    'Investigation and Commencement of Repair (Scotland) Regulations 2026: '
                    'investigate damp or mould within 10 working days, written summary within '
                    '3 working days, start repairs within 5 working days, and social landlords '
                    'complete repairs within 20 working days of starting. This app tracks the '
                    'investigation deadline only. Applies to damp and mould reports.'
                ),
            },
            {
                'severity': 'routine', 'unit': 'working_days', 'period': 20,
                'milestone': 'Complete the repair (example landlord policy)',
                'legal_source': '', 'is_demonstration': True,
                'notes': (
                    'DEMONSTRATION ONLY. No statutory deadline for routine repairs is used here. '
                    '20 working days is an example landlord policy, not a legal requirement.'
                ),
            },
        ],
    },
]


def add_rule_sets(apps, schema_editor):
    RuleSet = apps.get_model('repairs', 'RuleSet')
    DeadlineRule = apps.get_model('repairs', 'DeadlineRule')
    for data in RULE_SETS:
        rule_set, created = RuleSet.objects.get_or_create(
            name=data['name'],
            defaults={
                'region': data['region'],
                'description': data['description'],
                'is_active': False,
            },
        )
        if not created:
            continue  # someone already has a rule set with this name: leave it alone
        for rule in data['rules']:
            DeadlineRule.objects.create(rule_set=rule_set, **rule)


class Migration(migrations.Migration):

    dependencies = [
        ('repairs', '0005_deadlines_and_bank_holidays'),
    ]

    operations = [
        migrations.AddField(
            model_name='ruleset',
            name='region',
            field=models.CharField(choices=[('england-and-wales', 'England and Wales'), ('scotland', 'Scotland')], default='england-and-wales', help_text='Which bank holiday calendar is used for working days.', max_length=30),
        ),
        migrations.AddField(
            model_name='ruleset',
            name='description',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='ruleset',
            name='at_risk_working_days',
            field=models.PositiveSmallIntegerField(default=2, help_text='Working-day deadlines this close are shown as at risk.'),
        ),
        migrations.AddField(
            model_name='ruleset',
            name='at_risk_hours',
            field=models.PositiveSmallIntegerField(default=6, help_text='Hourly deadlines this close are shown as at risk.'),
        ),
        migrations.AddField(
            model_name='deadlinerule',
            name='milestone',
            field=models.CharField(blank=True, help_text='What must be done by the deadline.', max_length=200),
        ),
        migrations.AddField(
            model_name='deadlinerule',
            name='legal_source',
            field=models.URLField(blank=True, help_text='Official source for this rule.'),
        ),
        migrations.AddField(
            model_name='deadlinerule',
            name='is_demonstration',
            field=models.BooleanField(default=False, help_text='Tick if this rule is NOT a legal requirement.'),
        ),
        migrations.AddField(
            model_name='deadlinerule',
            name='notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='case',
            name='rule_set',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cases', to='repairs.ruleset'),
        ),
        migrations.RunPython(add_rule_sets, migrations.RunPython.noop),
    ]
