from datetime import date, timedelta

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Case, DeadlineRule, RuleSet
from .utils import add_working_days
from .views import get_alert, get_deadline_days


class WorkingDaysTest(TestCase):
    def test_skips_weekend(self):
        # Friday 6 Nov 2026 + 1 working day = Monday 9 Nov
        self.assertEqual(add_working_days(date(2026, 11, 6), 1), date(2026, 11, 9))

    def test_five_days_is_one_week(self):
        # Monday 2 Nov 2026 + 5 working days = Monday 9 Nov
        self.assertEqual(add_working_days(date(2026, 11, 2), 5), date(2026, 11, 9))


class DeadlineRuleTest(TestCase):
    def test_fallback_when_no_active_rule_set(self):
        self.assertEqual(get_deadline_days('significant'), 5)

    def test_active_rule_set_is_used(self):
        rs = RuleSet.objects.create(name='Test', is_active=True)
        DeadlineRule.objects.create(rule_set=rs, severity='significant', working_days=3)
        self.assertEqual(get_deadline_days('significant'), 3)

    def test_only_one_rule_set_active(self):
        a = RuleSet.objects.create(name='A', is_active=True)
        b = RuleSet.objects.create(name='B', is_active=True)
        a.refresh_from_db()
        self.assertFalse(a.is_active)
        self.assertTrue(b.is_active)


class AlertTest(TestCase):
    def setUp(self):
        self.today = date.today()
        self.risk_date = add_working_days(self.today, 2)

    def test_overdue(self):
        case = Case(deadline=self.today - timedelta(days=1), status='in_progress')
        self.assertEqual(get_alert(case, self.today, self.risk_date), 'OVERDUE')

    def test_at_risk(self):
        case = Case(deadline=self.today, status='assigned')
        self.assertEqual(get_alert(case, self.today, self.risk_date), 'AT RISK')

    def test_no_alert_when_far_away(self):
        case = Case(deadline=self.today + timedelta(days=30), status='assigned')
        self.assertEqual(get_alert(case, self.today, self.risk_date), '')

    def test_completed_case_has_no_alert(self):
        case = Case(deadline=self.today - timedelta(days=5), status='completed')
        self.assertEqual(get_alert(case, self.today, self.risk_date), '')


class RoleAccessTest(TestCase):
    def make_user(self, username, group_name):
        user = User.objects.create_user(username, password='pass12345')
        user.groups.add(Group.objects.get_or_create(name=group_name)[0])
        return user

    def test_tenant_cannot_see_case_list(self):
        self.client.force_login(self.make_user('t1', 'Tenant'))
        self.assertEqual(self.client.get(reverse('case_list')).status_code, 403)

    def test_officer_can_see_case_list(self):
        self.client.force_login(self.make_user('o1', 'Housing Officer'))
        self.assertEqual(self.client.get(reverse('case_list')).status_code, 200)

    def test_only_manager_sees_dashboard(self):
        self.client.force_login(self.make_user('o1', 'Housing Officer'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 403)
        self.client.force_login(self.make_user('m1', 'Manager'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_only_contractor_sees_my_cases(self):
        self.client.force_login(self.make_user('o1', 'Housing Officer'))
        self.assertEqual(self.client.get(reverse('my_cases')).status_code, 403)
        self.client.force_login(self.make_user('c1', 'Contractor'))
        self.assertEqual(self.client.get(reverse('my_cases')).status_code, 200)

    def test_login_required(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 302)


class ReportSubmitTest(TestCase):
    def test_report_creates_case_audit_log_and_email(self):
        tenant = User.objects.create_user('t1', password='pass12345', email='t1@example.com')
        self.client.force_login(tenant)

        response = self.client.post(reverse('report_create'), {
            'description': 'Kitchen sink leaking',
            'severity': 'significant',
        })

        self.assertEqual(response.status_code, 302)
        case = Case.objects.get()
        self.assertEqual(case.status, 'reported')
        self.assertEqual(case.deadline, add_working_days(date.today(), 5))
        self.assertEqual(case.auditlog_set.count(), 1)
        self.assertEqual(len(mail.outbox), 1)