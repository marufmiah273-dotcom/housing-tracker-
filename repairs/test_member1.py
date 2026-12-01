"""Tests for Member 1 work: the contractor's My Cases page."""
from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import Case, Report

GOOD_PASSWORD = 'Str0ng-Repair-Pass!'


class ContractorDeadlineTimeTests(TestCase):
    def make_contractor(self, username):
        contractor = User.objects.create_user(username, password=GOOD_PASSWORD)
        group, _ = Group.objects.get_or_create(name='Contractor')
        contractor.groups.add(group)
        return contractor

    def make_case(self, tenant, contractor, text, due):
        report = Report.objects.create(tenant=tenant, description=text, severity='emergency')
        return Case.objects.create(
            report=report, status='assigned', contractor=contractor,
            deadline=due.date(), deadline_at=due, deadline_unit='hours', deadline_period=24,
        )

    def test_hourly_deadline_shows_time(self):
        tenant = User.objects.create_user('t1', password=GOOD_PASSWORD)
        contractor = self.make_contractor('c1')
        due = datetime(2026, 12, 2, 14, 30, tzinfo=ZoneInfo('Europe/London'))
        self.make_case(tenant, contractor, 'Gas leak', due)
        self.client.force_login(contractor)
        response = self.client.get(reverse('my_cases'))
        self.assertContains(response, '2 Dec 2026, 14:30')

    def test_soonest_exact_deadline_first(self):
        tenant = User.objects.create_user('t2', password=GOOD_PASSWORD)
        contractor = self.make_contractor('c2')
        london = ZoneInfo('Europe/London')
        # Same day, but the 09:00 case must come before the 17:00 case.
        self.make_case(tenant, contractor, 'Late case', datetime(2026, 12, 3, 17, 0, tzinfo=london))
        self.make_case(tenant, contractor, 'Early case', datetime(2026, 12, 3, 9, 0, tzinfo=london))
        self.client.force_login(contractor)
        page = self.client.get(reverse('my_cases')).content.decode()
        self.assertLess(page.index('Early case'), page.index('Late case'))
