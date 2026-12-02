"""Tests for Advanced Compliance and Deadline Management.

Covers: England/Scotland rule selection, deadlines stored on cases, deadline
history, overdue/at-risk states, workflow transitions, the dashboard,
permissions and the CSV report. Needs the database (Django TestCase).
"""
import csv
import io
import json
import os
import tempfile
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import compliance, deadlines, workflow
from .models import AuditLog, BankHoliday, Case, DeadlineHistory, Report, RuleSet

UK = ZoneInfo('Europe/London')
ENGLAND = "England - Awaab's Law (social housing)"
SCOTLAND = 'Scotland - Right to Repair and damp/mould rules'


def make_user(username, group_name=None):
    user = User.objects.create_user(username, password='pass12345', email=f'{username}@example.com')
    if group_name:
        user.groups.add(Group.objects.get_or_create(name=group_name)[0])
    return user


def make_report(tenant, severity='significant', reported_at=None, description='Leaking pipe'):
    report = Report.objects.create(tenant=tenant, description=description, severity=severity)
    if reported_at is not None:
        # created_at is auto_now_add, so change it with update() for fixed-date tests
        Report.objects.filter(pk=report.pk).update(created_at=reported_at)
        report.refresh_from_db()
    return report


def activate(name):
    rule_set = RuleSet.objects.get(name=name)
    compliance.activate_rule_set(rule_set)
    return rule_set


class SeededDataTest(TestCase):
    """Data added by migrations 0005 and 0006."""

    def test_bank_holidays_loaded_for_both_regions(self):
        self.assertTrue(BankHoliday.objects.filter(region='england-and-wales', date=date(2026, 12, 25)).exists())
        self.assertTrue(BankHoliday.objects.filter(region='scotland', date=date(2026, 11, 30)).exists())
        self.assertFalse(BankHoliday.objects.filter(region='england-and-wales', date=date(2026, 11, 30)).exists())

    def test_rule_sets_exist_but_are_not_active(self):
        self.assertTrue(RuleSet.objects.filter(name=ENGLAND, region='england-and-wales').exists())
        self.assertTrue(RuleSet.objects.filter(name=SCOTLAND, region='scotland').exists())
        self.assertFalse(RuleSet.objects.filter(is_active=True).exists())

    def test_demonstration_rules_are_marked(self):
        for name in (ENGLAND, SCOTLAND):
            rules = {r.severity: r for r in RuleSet.objects.get(name=name).deadline_rules.all()}
            self.assertTrue(rules['routine'].is_demonstration)
            self.assertFalse(rules['emergency'].is_demonstration)
            self.assertFalse(rules['significant'].is_demonstration)
            self.assertTrue(rules['emergency'].legal_source.startswith('https://'))

    def test_england_emergency_is_24_hours(self):
        rule = RuleSet.objects.get(name=ENGLAND).deadline_rules.get(severity='emergency')
        self.assertEqual((rule.unit, rule.period), (deadlines.HOURS, 24))


class RuleSelectionTest(TestCase):
    def setUp(self):
        self.tenant = make_user('tenant')

    def test_fallback_when_no_rule_set_active(self):
        case = compliance.assign_deadline(Case(report=make_report(self.tenant)), 'test')
        self.assertEqual(case.deadline_unit, deadlines.WORKING_DAYS)
        self.assertEqual(case.deadline_period, 5)
        self.assertEqual(case.rule_region, '')
        self.assertTrue(case.rule_label.startswith(compliance.FALLBACK_LABEL))

    def test_england_emergency_uses_24_hours(self):
        activate(ENGLAND)
        reported = datetime(2026, 11, 27, 15, 0, tzinfo=UK)   # a Friday
        case = compliance.assign_deadline(
            Case(report=make_report(self.tenant, 'emergency', reported)), 'test')
        self.assertEqual(case.deadline_at, reported + timedelta(hours=24))
        self.assertEqual(case.deadline_unit, deadlines.HOURS)
        self.assertEqual(case.rule_region, 'england-and-wales')
        self.assertEqual(case.rule_set.name, ENGLAND)

    def test_england_significant_skips_christmas_holidays(self):
        activate(ENGLAND)
        reported = datetime(2026, 12, 21, 10, 0, tzinfo=UK)
        case = compliance.assign_deadline(
            Case(report=make_report(self.tenant, 'significant', reported)), 'test')
        # 10 working days skipping 25 Dec, 28 Dec and 1 Jan -> Thu 7 Jan 2027
        self.assertEqual(case.deadline, date(2027, 1, 7))

    def test_scotland_uses_scottish_holidays(self):
        activate(SCOTLAND)
        reported = datetime(2026, 11, 27, 10, 0, tzinfo=UK)   # Friday before St Andrew's Day
        case = compliance.assign_deadline(
            Case(report=make_report(self.tenant, 'emergency', reported)), 'test')
        # 1 working day; Mon 30 Nov is a Scottish bank holiday -> Tue 1 Dec
        self.assertEqual(case.deadline, date(2026, 12, 1))
        self.assertEqual(case.rule_region, 'scotland')

    def test_switching_rule_sets_keeps_existing_deadlines(self):
        activate(ENGLAND)
        old = compliance.assign_deadline(Case(report=make_report(self.tenant, 'emergency')), 'test')
        old_deadline = old.deadline_at
        activate(SCOTLAND)
        self.assertEqual(RuleSet.objects.filter(is_active=True).count(), 1)
        old.refresh_from_db()
        self.assertEqual(old.deadline_at, old_deadline)
        new = compliance.assign_deadline(Case(report=make_report(self.tenant, 'emergency')), 'test')
        self.assertEqual(new.deadline_unit, deadlines.WORKING_DAYS)

    def test_deadline_history_keeps_every_deadline(self):
        case = compliance.assign_deadline(Case(report=make_report(self.tenant)), 'first')
        activate(ENGLAND)
        compliance.assign_deadline(case, 'recalculated')
        history = list(DeadlineHistory.objects.filter(case=case).order_by('id').values_list('reason', flat=True))
        self.assertEqual(history, ['first', 'recalculated'])

    def test_report_form_uses_active_rules(self):
        activate(ENGLAND)
        self.client.force_login(self.tenant)
        self.client.post(reverse('report_create'), {'description': 'No heating', 'severity': 'emergency'})
        case = Case.objects.get()
        self.assertEqual(case.deadline_unit, deadlines.HOURS)
        self.assertEqual(case.deadline_history.count(), 1)


class CaseStateTest(TestCase):
    def setUp(self):
        self.tenant = make_user('tenant')
        self.now = timezone.now()

    def case(self, **fields):
        return Case.objects.create(report=make_report(self.tenant), **fields)

    def test_overdue_at_risk_on_track(self):
        overdue = self.case(deadline_at=self.now - timedelta(hours=1), deadline_unit=deadlines.HOURS)
        at_risk = self.case(deadline_at=self.now + timedelta(hours=2), deadline_unit=deadlines.HOURS)
        on_track = self.case(deadline_at=self.now + timedelta(days=30), deadline_unit=deadlines.WORKING_DAYS)
        self.assertEqual(compliance.case_state(overdue, self.now), deadlines.OVERDUE)
        self.assertEqual(compliance.case_state(at_risk, self.now), deadlines.AT_RISK)
        self.assertEqual(compliance.case_state(on_track, self.now), deadlines.ON_TRACK)

    def test_rule_set_at_risk_hours_are_used(self):
        rule_set = RuleSet.objects.get(name=ENGLAND)
        rule_set.at_risk_hours = 1
        rule_set.save()
        case = self.case(deadline_at=self.now + timedelta(hours=2), deadline_unit=deadlines.HOURS, rule_set=rule_set)
        self.assertEqual(compliance.case_state(case, self.now), deadlines.ON_TRACK)

    def test_old_case_with_only_a_date(self):
        case = self.case(deadline=date.today() - timedelta(days=3))
        self.assertEqual(compliance.case_state(case), deadlines.OVERDUE)

    def test_completed_on_time_and_late(self):
        deadline = self.now - timedelta(days=1)
        met = self.case(status='completed', deadline_at=deadline, completed_at=deadline - timedelta(hours=1))
        missed = self.case(status='completed', deadline_at=deadline, completed_at=deadline + timedelta(hours=1))
        self.assertEqual(compliance.case_state(met), deadlines.MET)
        self.assertEqual(compliance.case_state(missed), deadlines.MISSED)


class WorkflowTest(TestCase):
    def setUp(self):
        self.tenant = make_user('tenant', 'Tenant')
        self.officer = make_user('officer', 'Housing Officer')
        self.contractor = make_user('builder', 'Contractor')
        self.other = make_user('other_builder', 'Contractor')
        self.case = compliance.assign_deadline(Case(report=make_report(self.tenant)), 'test')

    def assign(self, contractor=None):
        self.client.force_login(self.officer)
        return self.client.post(reverse('case_assign', args=[self.case.id]),
                                {'contractor': (contractor or self.contractor).id})

    def update(self, status, user=None):
        self.client.force_login(user or self.contractor)
        return self.client.post(reverse('case_update', args=[self.case.id]), {'status': status})

    def test_full_valid_workflow(self):
        self.assertEqual(self.assign().status_code, 302)
        self.assertEqual(self.update('in_progress').status_code, 302)
        self.assertEqual(self.update('completed').status_code, 302)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, 'completed')
        self.assertIsNotNone(self.case.completed_at)
        actions = list(self.case.auditlog_set.values_list('action', flat=True))
        self.assertIn('Assigned to builder', actions)
        self.assertIn('Status changed to in_progress', actions)
        self.assertIn('Status changed to completed', actions)
        self.assertTrue(any(a.startswith('Completed ') for a in actions))

    def test_cannot_skip_in_progress(self):
        self.assign()
        response = self.update('completed')
        self.assertEqual(response.status_code, 400)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, 'assigned')
        self.assertIsNone(self.case.completed_at)

    def test_cannot_go_backwards(self):
        self.assign()
        self.update('in_progress')
        self.assertEqual(self.update('in_progress').status_code, 400)

    def test_completed_case_cannot_be_reassigned(self):
        self.assign()
        self.update('in_progress')
        self.update('completed')
        response = self.assign(self.other)
        self.assertEqual(response.status_code, 400)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, 'completed')
        self.assertEqual(self.case.contractor, self.contractor)

    def test_reassign_in_progress_case_is_logged(self):
        self.assign()
        self.update('in_progress')
        self.assign(self.other)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, 'assigned')
        self.assertTrue(self.case.auditlog_set.filter(action='Assigned to other_builder (was In Progress)').exists())

    def test_other_contractor_cannot_update(self):
        self.assign()
        self.assertEqual(self.update('in_progress', user=self.other).status_code, 404)

    def test_tenant_cannot_assign(self):
        self.client.force_login(self.tenant)
        response = self.client.post(reverse('case_assign', args=[self.case.id]), {'contractor': self.contractor.id})
        self.assertEqual(response.status_code, 403)

    def test_contractor_cannot_assign_with_workflow_function(self):
        with self.assertRaises(workflow.TransitionError):
            workflow.change_status(self.case, 'assigned', self.contractor, contractor=self.contractor)

    def test_unknown_status_rejected(self):
        with self.assertRaises(workflow.TransitionError):
            workflow.check_transition(self.case, 'cancelled', self.officer)

    def test_allowed_next_statuses(self):
        self.assertEqual(workflow.allowed_next_statuses(self.case, self.officer), ['assigned'])
        self.assertEqual(workflow.allowed_next_statuses(self.case, self.contractor), [])
        workflow.change_status(self.case, 'assigned', self.officer, contractor=self.contractor)
        self.assertEqual(workflow.allowed_next_statuses(self.case, self.contractor), ['in_progress'])

    def test_completion_records_outcome(self):
        workflow.change_status(self.case, 'assigned', self.officer, contractor=self.contractor)
        workflow.change_status(self.case, 'in_progress', self.contractor)
        workflow.change_status(self.case, 'completed', self.contractor)
        self.case.refresh_from_db()
        self.assertEqual(compliance.case_state(self.case), deadlines.MET)
        self.assertTrue(AuditLog.objects.filter(case=self.case, action__endswith='Completed on time').exists())


class DashboardTest(TestCase):
    def setUp(self):
        self.manager = make_user('manager', 'Manager')
        tenant = make_user('tenant')
        now = timezone.now()
        past = now - timedelta(days=1)

        def case(severity, region='england-and-wales', **fields):
            return Case.objects.create(report=make_report(tenant, severity), rule_region=region, **fields)

        self.overdue = case('emergency', deadline_at=now - timedelta(hours=1), deadline_unit='hours', status='assigned')
        self.at_risk = case('emergency', deadline_at=now + timedelta(hours=2), deadline_unit='hours')
        self.on_track = case('significant', region='scotland', deadline_at=now + timedelta(days=30),
                             deadline_unit='working_days', status='in_progress')
        self.met = case('significant', region='scotland', deadline_at=past, status='completed',
                        completed_at=past - timedelta(hours=3))
        self.missed = case('routine', deadline_at=past, status='completed', completed_at=now)
        self.client.force_login(self.manager)

    def stats(self, **params):
        response = self.client.get(reverse('dashboard'), params)
        self.assertEqual(response.status_code, 200)
        return response.context['stats']

    def test_overall_statistics(self):
        stats = self.stats()
        self.assertEqual(stats['total'], 5)
        self.assertEqual(stats['completed'], 2)
        self.assertEqual(stats['outstanding'], 3)
        self.assertEqual(stats['overdue'], 1)
        self.assertEqual(stats['at_risk'], 1)
        self.assertEqual(stats['on_track'], 1)
        self.assertEqual(stats['on_time_pct'], 50)

    def test_status_chart_counts(self):
        counts = {row['key']: row['count'] for row in self.stats()['by_status']}
        self.assertEqual(counts, {'reported': 1, 'assigned': 1, 'in_progress': 1, 'completed': 2})

    def test_severity_statistics(self):
        rows = {row['key']: row for row in self.stats()['by_severity']}
        self.assertEqual(rows['emergency']['total'], 2)
        self.assertEqual(rows['emergency']['overdue'], 1)
        self.assertEqual(rows['significant']['on_time_pct'], 100)
        self.assertEqual(rows['routine']['on_time_pct'], 0)

    def test_region_statistics(self):
        rows = {row['key']: row for row in self.stats()['by_region']}
        self.assertEqual(rows['england-and-wales']['total'], 3)
        self.assertEqual(rows['scotland']['total'], 2)
        self.assertEqual(rows['scotland']['on_time_pct'], 100)

    def test_filters(self):
        self.assertEqual(self.stats(severity='emergency')['total'], 2)
        self.assertEqual(self.stats(status='completed')['total'], 2)
        self.assertEqual(self.stats(region='scotland')['total'], 2)
        old = datetime(2025, 1, 6, 12, 0, tzinfo=UK)
        Report.objects.filter(pk=self.overdue.report.pk).update(created_at=old)
        self.assertEqual(self.stats(date_from='2025-01-01', date_to='2025-01-31')['total'], 1)
        self.assertEqual(self.stats(date_from='2026-01-01')['total'], 4)

    def test_invalid_date_range_is_ignored(self):
        response = self.client.get(reverse('dashboard'), {'date_from': '2026-12-01', 'date_to': '2026-01-01'})
        self.assertEqual(response.context['stats']['total'], 5)
        self.assertTrue(response.context['form'].errors)

    def test_empty_dashboard(self):
        Case.objects.all().delete()
        stats = self.stats()
        self.assertEqual(stats['total'], 0)
        self.assertIsNone(stats['on_time_pct'])

    def test_problem_cases_listed(self):
        response = self.client.get(reverse('dashboard'))
        ids = {c.id for c in response.context['problem_cases']}
        self.assertEqual(ids, {self.overdue.id, self.at_risk.id})


class PermissionTest(TestCase):
    def setUp(self):
        self.officer = make_user('officer', 'Housing Officer')
        self.manager = make_user('manager', 'Manager')
        self.tenant = make_user('tenant', 'Tenant')

    def test_csv_and_rules_need_manager(self):
        for name in ('compliance_csv', 'compliance_rules', 'dashboard'):
            self.client.force_login(self.officer)
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)
            self.client.force_login(self.tenant)
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)
            self.client.force_login(self.manager)
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_anonymous_redirected_to_login(self):
        for name in ('compliance_csv', 'compliance_rules', 'dashboard'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)

    def test_manager_can_switch_rules(self):
        scotland = RuleSet.objects.get(name=SCOTLAND)
        self.client.force_login(self.manager)
        response = self.client.post(reverse('activate_rule_set', args=[scotland.id]))
        self.assertEqual(response.status_code, 302)
        scotland.refresh_from_db()
        self.assertTrue(scotland.is_active)

    def test_officer_cannot_switch_rules(self):
        scotland = RuleSet.objects.get(name=SCOTLAND)
        self.client.force_login(self.officer)
        self.assertEqual(self.client.post(reverse('activate_rule_set', args=[scotland.id])).status_code, 403)
        scotland.refresh_from_db()
        self.assertFalse(scotland.is_active)

    def test_switch_needs_post(self):
        scotland = RuleSet.objects.get(name=SCOTLAND)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse('activate_rule_set', args=[scotland.id])).status_code, 405)


class CsvReportTest(TestCase):
    def setUp(self):
        self.manager = make_user('manager', 'Manager')
        self.tenant = make_user('tenant')
        activate(ENGLAND)
        self.emergency = compliance.assign_deadline(
            Case(report=make_report(self.tenant, 'emergency', description='=HYPERLINK("http://x")')), 'test')
        self.routine = compliance.assign_deadline(Case(report=make_report(self.tenant, 'routine')), 'test')
        self.client.force_login(self.manager)

    def rows(self, **params):
        response = self.client.get(reverse('compliance_csv'), params)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/csv'))
        self.assertIn('attachment;', response['Content-Disposition'])
        return list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))

    def test_header_and_rows(self):
        rows = self.rows()
        self.assertEqual(rows[0], compliance.CSV_HEADER)
        self.assertEqual(len(rows), 3)
        by_ref = {row[0]: dict(zip(rows[0], row)) for row in rows[1:]}
        emergency = by_ref[f'Case #{self.emergency.id}']
        self.assertEqual(emergency['Severity'], 'Emergency')
        self.assertEqual(emergency['Status'], 'Reported')
        self.assertEqual(emergency['Bank holiday calendar'], 'England and Wales')
        self.assertEqual(emergency['Demonstration-only rule'], 'No')
        self.assertEqual(emergency['Compliance outcome'], 'On track')
        self.assertNotEqual(emergency['Deadline'], '')
        self.assertEqual(by_ref[f'Case #{self.routine.id}']['Demonstration-only rule'], 'Yes')

    def test_completed_case_has_completion_time_and_outcome(self):
        self.routine.status = 'completed'
        self.routine.completed_at = timezone.now()
        self.routine.save()
        row = dict(zip(compliance.CSV_HEADER, self.rows(status='completed')[1]))
        self.assertEqual(row['Compliance outcome'], 'Completed on time')
        self.assertNotEqual(row['Completed at'], '')

    def test_filters_apply_to_csv(self):
        self.assertEqual(len(self.rows(severity='routine')), 2)

    def test_formula_injection_is_neutralised(self):
        rows = self.rows(severity='emergency')
        description = rows[1][compliance.CSV_HEADER.index('Description')]
        self.assertTrue(description.startswith("'="))

    def test_safe_csv_value(self):
        self.assertEqual(compliance.safe_csv_value('+44 123'), "'+44 123")
        self.assertEqual(compliance.safe_csv_value('Leak'), 'Leak')
        self.assertEqual(compliance.safe_csv_value(None), '')


class ImportBankHolidaysTest(TestCase):
    def test_import_from_file_adds_missing_days_only(self):
        data = {
            'england-and-wales': {'events': [
                {'date': '2028-01-03', 'title': "New Year's Day (substitute day)"},
                {'date': '2026-12-25', 'title': 'Christmas Day'},   # already loaded
            ]},
            'scotland': {'events': [{'date': '2028-01-04', 'title': '2nd January (substitute day)'}]},
            'northern-ireland': {'events': [{'date': '2028-03-17', 'title': "St Patrick's Day"}]},
        }
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as handle:
            json.dump(data, handle)
        try:
            before = BankHoliday.objects.count()
            call_command('import_bank_holidays', file=handle.name, stdout=io.StringIO())
            self.assertEqual(BankHoliday.objects.count(), before + 2)
            call_command('import_bank_holidays', file=handle.name, stdout=io.StringIO())
            self.assertEqual(BankHoliday.objects.count(), before + 2)
        finally:
            os.remove(handle.name)
