"""Tests for Member 1 work: contractor, PDF, tenant deadlines and profiles."""
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import BankHoliday, Case, Profile, Report, ENGLAND_AND_WALES
from .pdf import build_case_pdf

GOOD_PASSWORD = 'Str0ng-Repair-Pass!'


class ContractorDeadlineTimeTests(TestCase):
    def make_contractor(self, username):
        contractor = User.objects.create_user(
            username, password=GOOD_PASSWORD,
        )
        group, _ = Group.objects.get_or_create(name='Contractor')
        contractor.groups.add(group)
        return contractor

    def make_case(self, tenant, contractor, text, due):
        report = Report.objects.create(
            tenant=tenant,
            description=text,
            severity='emergency',
        )
        return Case.objects.create(
            report=report,
            status='assigned',
            contractor=contractor,
            deadline=due.date(),
            deadline_at=due,
            deadline_unit='hours',
            deadline_period=24,
        )

    def test_hourly_deadline_shows_time(self):
        tenant = User.objects.create_user(
            't1', password=GOOD_PASSWORD,
        )
        contractor = self.make_contractor('c1')
        due = datetime(
            2026, 12, 2, 14, 30,
            tzinfo=ZoneInfo('Europe/London'),
        )
        self.make_case(tenant, contractor, 'Gas leak', due)
        self.client.force_login(contractor)
        response = self.client.get(reverse('my_cases'))
        self.assertContains(response, '2 Dec 2026, 14:30')

    def test_soonest_exact_deadline_first(self):
        tenant = User.objects.create_user(
            't2', password=GOOD_PASSWORD,
        )
        contractor = self.make_contractor('c2')
        london = ZoneInfo('Europe/London')

        # Same day, but the 09:00 case must come before the 17:00 case.
        self.make_case(
            tenant,
            contractor,
            'Late case',
            datetime(2026, 12, 3, 17, 0, tzinfo=london),
        )
        self.make_case(
            tenant,
            contractor,
            'Early case',
            datetime(2026, 12, 3, 9, 0, tzinfo=london),
        )

        self.client.force_login(contractor)
        page = self.client.get(reverse('my_cases')).content.decode()
        self.assertLess(
            page.index('Early case'),
            page.index('Late case'),
        )


class PdfDeadlineTests(TestCase):
    def make_case(self, deadline=None, deadline_at=None, unit=''):
        report = SimpleNamespace(
            tenant=None,
            severity='emergency',
            description='Test repair report',
            created_at=datetime(
                2026, 12, 1, 14, 30,
                tzinfo=ZoneInfo('Europe/London'),
            ),
        )
        return SimpleNamespace(
            id=1,
            report=report,
            contractor=None,
            deadline=deadline,
            deadline_at=deadline_at,
            deadline_unit=unit,
            get_status_display=lambda: 'Assigned',
        )

    def check_pdf_deadline(self, case, expected):
        with patch('repairs.pdf.Table') as table:
            with patch('repairs.pdf.SimpleDocTemplate'):
                build_case_pdf(case, [])

        rows = table.call_args_list[0].args[0]
        self.assertIn(['Deadline', expected], rows)

    def test_hourly_pdf_deadline_shows_time(self):
        due = datetime(
            2026, 12, 2, 14, 30,
            tzinfo=ZoneInfo('Europe/London'),
        )
        case = self.make_case(due.date(), due, 'hours')
        self.check_pdf_deadline(case, '02 Dec 2026, 14:30')

    def test_date_based_pdf_deadline(self):
        case = self.make_case(date(2026, 12, 10))
        self.check_pdf_deadline(case, '10 Dec 2026')

    def test_missing_pdf_deadline(self):
        case = self.make_case()
        self.check_pdf_deadline(case, '-')


class TenantDeadlineTests(TestCase):
    def setUp(self):
        self.tenant = User.objects.create_user(
            'tenant_deadline_test',
            password=GOOD_PASSWORD,
        )
        group, _ = Group.objects.get_or_create(name='Tenant')
        self.tenant.groups.add(group)
        self.client.force_login(self.tenant)

        self.london = ZoneInfo('Europe/London')
        self.now = datetime(
            2026, 12, 2, 12, 0, tzinfo=self.london,
        )

    def make_case(
        self, due=None, unit='', status='reported',
        legacy_date=None,
    ):
        report = Report.objects.create(
            tenant=self.tenant,
            description='Tenant deadline test repair',
            severity='emergency',
        )
        return Case.objects.create(
            report=report,
            status=status,
            deadline=due.date() if due else legacy_date,
            deadline_at=due,
            deadline_unit=unit,
        )

    def check_pages(self, expected):
        # Freeze the current time for repeatable test results.
        with patch('repairs.views.timezone.now', return_value=self.now):
            for page in ('home', 'my_reports'):
                with self.subTest(page=page):
                    response = self.client.get(reverse(page))
                    self.assertEqual(response.status_code, 200)
                    for text in expected:
                        self.assertContains(response, text)

    def test_hourly_deadline_shows_exact_time(self):
        due = datetime(
            2026, 12, 2, 18, 0, tzinfo=self.london,
        )
        self.make_case(due, 'hours')
        self.check_pages([
            '2 Dec 2026, 18:00',
            '6 hours left',
        ])

    def test_hourly_deadline_overdue_on_same_day(self):
        due = datetime(
            2026, 12, 2, 10, 0, tzinfo=self.london,
        )
        self.make_case(due, 'hours')
        self.check_pages([
            '2 Dec 2026, 10:00',
            'Overdue',
        ])

    def test_partial_hour_rounds_up(self):
        due = datetime(
            2026, 12, 2, 12, 30, tzinfo=self.london,
        )
        self.make_case(due, 'hours')
        self.check_pages(['1 hour left'])

    def test_working_day_deadline_excludes_weekend(self):
        due = datetime(
            2026, 12, 7, 23, 59, tzinfo=self.london,
        )
        self.make_case(due, 'working_days')
        self.check_pages([
            '7 Dec 2026',
            '3 working days left',
        ])

    def test_completed_repair(self):
        due = datetime(
            2026, 12, 2, 10, 0, tzinfo=self.london,
        )
        self.make_case(due, 'hours', status='completed')

        # Check the actual deadline badge on both tenant pages.
        with patch('repairs.views.timezone.now', return_value=self.now):
            for page in ('home', 'my_reports'):
                with self.subTest(page=page):
                    response = self.client.get(reverse(page))
                    self.assertEqual(response.status_code, 200)

                    self.assertContains(
                        response,
                        '<span class="cd">Completed</span>',
                        html=True,
                    )

                    self.assertNotContains(
                        response,
                        '<span class="cd bad">Overdue</span>',
                        html=True,
                    )

    def test_missing_deadline(self):
        self.make_case()
        self.check_pages(['No deadline'])

    def test_legacy_date_only_deadline(self):
        self.make_case(legacy_date=date(2026, 12, 4))
        self.check_pages([
            '4 Dec 2026',
            '2 working days left',
        ])

    def test_working_day_deadline_excludes_bank_holiday(self):
        BankHoliday.objects.get_or_create(
            date=date(2026, 12, 3),
            region=ENGLAND_AND_WALES,
            defaults={'name': 'Test bank holiday'},
        )

        due = datetime(
            2026, 12, 7, 23, 59, tzinfo=self.london,
        )

        case = self.make_case(due, 'working_days')
        case.rule_region = ENGLAND_AND_WALES
        case.save(update_fields=['rule_region'])

        self.check_pages([
            '7 Dec 2026',
            '2 working days left',
        ])

    def test_future_weekend_deadline_not_due_today(self):
        self.now = datetime(
            2026, 12, 5, 12, 0, tzinfo=self.london,
        )

        self.make_case(legacy_date=date(2026, 12, 6))

        self.check_pages([
            '6 Dec 2026',
            '0 working days left',
        ])


class ProfileRoleTests(TestCase):
    """Tests for role-specific profile fields and data preservation."""

    def make_user(self, username, role=None, is_staff=False):
        user = User.objects.create_user(
            username=username,
            password=GOOD_PASSWORD,
            is_staff=is_staff,
        )

        if role:
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)

        return user

    def test_tenant_profile_shows_visit_fields(self):
        tenant = self.make_user('profile_tenant', 'Tenant')
        self.client.force_login(tenant)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="best_time"')
        self.assertContains(response, 'name="access_note"')
        self.assertContains(response, 'name="email_updates"')
        self.assertContains(response, 'name="app_alerts"')
        self.assertContains(
            response,
            'Your contact details help the contractor reach you.',
        )

    def test_non_tenant_profiles_hide_visit_fields(self):
        roles = [
            ('officer', 'Housing Officer', False),
            ('manager', 'Manager', False),
            ('contractor', 'Contractor', False),
            ('admin', None, True),
        ]

        for username, role, is_staff in roles:
            with self.subTest(role=username):
                user = self.make_user(
                    username, role, is_staff,
                )
                self.client.force_login(user)

                response = self.client.get(reverse('profile'))

                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'name="best_time"')
                self.assertNotContains(response, 'name="access_note"')
                self.assertContains(response, 'name="email"')
                self.assertContains(response, 'name="phone"')
                self.assertContains(response, 'name="email_updates"')
                self.assertContains(response, 'name="app_alerts"')
                self.assertContains(
                    response,
                    'Manage your contact details and notification preferences.',
                )

    def test_staff_save_preserves_existing_visit_fields(self):
        user = self.make_user('profile_staff', 'Housing Officer')
        prof, _ = Profile.objects.get_or_create(user=user)

        prof.best_time = 'morning'
        prof.access_note = 'Existing access instructions'
        prof.save()

        self.client.force_login(user)

        response = self.client.post(reverse('profile'), {
            'email': 'staff@example.com',
            'phone': '07123456789',
            'app_alerts': 'on',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Saved.')

        prof.refresh_from_db()
        user.refresh_from_db()

        self.assertEqual(prof.best_time, 'morning')
        self.assertEqual(
            prof.access_note,
            'Existing access instructions',
        )
        self.assertEqual(user.email, 'staff@example.com')
        self.assertEqual(prof.phone, '07123456789')
        self.assertFalse(prof.email_updates)
        self.assertTrue(prof.app_alerts)

    def test_non_tenant_cannot_modify_hidden_fields(self):
        user = self.make_user('profile_contractor', 'Contractor')
        prof, _ = Profile.objects.get_or_create(user=user)

        prof.best_time = 'morning'
        prof.access_note = 'Original access note'
        prof.save()

        self.client.force_login(user)

        response = self.client.post(reverse('profile'), {
            'email': 'contractor@example.com',
            'phone': '07123456789',
            'best_time': 'afternoon',
            'access_note': 'Unauthorised change',
            'email_updates': 'on',
        })

        self.assertEqual(response.status_code, 200)

        prof.refresh_from_db()

        self.assertEqual(prof.best_time, 'morning')
        self.assertEqual(prof.access_note, 'Original access note')
        self.assertTrue(prof.email_updates)
        self.assertFalse(prof.app_alerts)

    def test_tenant_can_update_all_profile_fields(self):
        tenant = self.make_user('tenant_edit', 'Tenant')
        self.client.force_login(tenant)

        response = self.client.post(reverse('profile'), {
            'email': 'tenant@example.com',
            'phone': '07987654321',
            'best_time': 'afternoon',
            'access_note': 'Please ring the doorbell.',
            'email_updates': 'on',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Saved.')

        prof = Profile.objects.get(user=tenant)
        tenant.refresh_from_db()

        self.assertEqual(tenant.email, 'tenant@example.com')
        self.assertEqual(prof.phone, '07987654321')
        self.assertEqual(prof.best_time, 'afternoon')
        self.assertEqual(
            prof.access_note,
            'Please ring the doorbell.',
        )
        self.assertTrue(prof.email_updates)
        self.assertFalse(prof.app_alerts)

    def test_legacy_ungrouped_tenant_retains_visit_fields(self):
        user = self.make_user('legacy_profile')
        self.client.force_login(user)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="best_time"')
        self.assertContains(response, 'name="access_note"')

    def test_explicit_tenant_role_retains_visit_fields(self):
        user = self.make_user('mixed_role_profile', 'Tenant')

        group, _ = Group.objects.get_or_create(name='Manager')
        user.groups.add(group)

        self.client.force_login(user)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="best_time"')
        self.assertContains(response, 'name="access_note"')