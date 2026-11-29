"""Member 3 integration and security tests (final stage).

These tests add to repairs/test_member3.py and reuse its helpers. They cover:
notification pages and ownership, email safety, Member 2's deadline engine
driving the reminder command, role-based access, CSRF, secure photo uploads
and one complete repair from report to tenant feedback.
"""
import shutil
import tempfile
from datetime import timedelta
from io import BytesIO, StringIO
from unittest.mock import patch

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from . import deadlines
from .forms import AssignForm, ReportForm
from .models import AuditLog, Case, Notification, NotificationDelivery, Report, RuleSet
from .notifications import notify_user
from .test_member3 import Member3TestBase
from .workflow import change_status

TEMP_MEDIA = tempfile.mkdtemp(prefix='m3-test-media-')


def tearDownModule():
    shutil.rmtree(TEMP_MEDIA, ignore_errors=True)


def image_upload(name, fmt='PNG', size=(4, 4), **save_options):
    buffer = BytesIO()
    Image.new('RGB', size, 'blue').save(buffer, format=fmt, **save_options)
    content_type = {'PNG': 'image/png', 'JPEG': 'image/jpeg', 'GIF': 'image/gif'}[fmt]
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


# ---------------------------------------------------------------------------
# Notifications: creation, titles, ownership, read/unread, links
# ---------------------------------------------------------------------------

@override_settings(SITE_URL='http://testserver')
class NotificationFeatureTests(Member3TestBase):
    def setUp(self):
        self.tenant = self.make_user('n-tenant', 'Tenant')
        self.officer = self.make_user('n-officer', 'Housing Officer')

    def test_in_app_notification_is_created_for_a_new_event(self):
        # Regression: notify_user() used to fail with DoesNotExist because the
        # in-app ledger row was never created before it was locked.
        created = notify_user(self.tenant, 'First ever update', event_key='first-event', title='Hello')
        self.assertTrue(created)
        note = Notification.objects.get(user=self.tenant)
        self.assertEqual(note.title, 'Hello')
        self.assertFalse(note.is_read)
        self.assertTrue(NotificationDelivery.objects.filter(
            user=self.tenant, channel='app', status='sent').exists())

    def test_report_submission_notifies_tenant_and_staff_with_titles_and_email(self):
        self.client.force_login(self.tenant)
        response = self.client.post(reverse('report_create'), {
            'description': 'Damp in the bedroom', 'severity': 'significant',
        })
        self.assertEqual(response.status_code, 302)
        case = Case.objects.get()
        self.assertEqual(Notification.objects.get(user=self.tenant, case=case).title, 'Report received')
        self.assertEqual(Notification.objects.get(user=self.officer, case=case).title, 'New repair report')
        recipients = sorted(address for message in mail.outbox for address in message.to)
        self.assertEqual(recipients, sorted([self.tenant.email, self.officer.email]))
        self.assertIn('http://testserver/notifications/', mail.outbox[0].body)

    def test_viewing_the_page_does_not_mark_notifications_read(self):
        Notification.objects.create(user=self.tenant, message='Unread item')
        self.client.force_login(self.tenant)
        response = self.client.get(reverse('notifications'))
        self.assertContains(response, 'Unread item')
        self.assertFalse(Notification.objects.get(user=self.tenant).is_read)

    def test_unread_counter_counts_only_own_unread(self):
        Notification.objects.create(user=self.tenant, message='one')
        Notification.objects.create(user=self.tenant, message='two')
        Notification.objects.create(user=self.tenant, message='old', is_read=True)
        Notification.objects.create(user=self.officer, message='not mine')
        self.client.force_login(self.tenant)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['notif_count'], 2)

    def test_mark_one_notification_read(self):
        first = Notification.objects.create(user=self.tenant, message='first')
        second = Notification.objects.create(user=self.tenant, message='second')
        self.client.force_login(self.tenant)
        response = self.client.post(reverse('notification_read', args=[first.pk]))
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertTrue(first.is_read)
        self.assertFalse(second.is_read)

    def test_mark_all_read_changes_only_the_current_users_notifications(self):
        Notification.objects.create(user=self.tenant, message='mine 1')
        Notification.objects.create(user=self.tenant, message='mine 2')
        theirs = Notification.objects.create(user=self.officer, message='theirs')
        self.client.force_login(self.tenant)
        self.client.post(reverse('notifications_read_all'))
        self.assertFalse(Notification.objects.filter(user=self.tenant, is_read=False).exists())
        theirs.refresh_from_db()
        self.assertFalse(theirs.is_read)

    def test_another_users_notification_gives_404_and_is_unchanged(self):
        theirs = Notification.objects.create(user=self.officer, message='private')
        self.client.force_login(self.tenant)
        self.assertEqual(self.client.post(reverse('notification_read', args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('notification_open', args=[theirs.pk])).status_code, 404)
        theirs.refresh_from_db()
        self.assertFalse(theirs.is_read)

    def test_mark_read_and_open_reject_get_requests(self):
        note = Notification.objects.create(user=self.tenant, message='x')
        self.client.force_login(self.tenant)
        self.assertEqual(self.client.get(reverse('notification_read', args=[note.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse('notification_open', args=[note.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse('notifications_read_all')).status_code, 405)
        note.refresh_from_db()
        self.assertFalse(note.is_read)

    def test_mark_read_without_csrf_token_is_refused(self):
        note = Notification.objects.create(user=self.tenant, message='x')
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.tenant)
        self.assertEqual(client.post(reverse('notification_read', args=[note.pk])).status_code, 403)
        note.refresh_from_db()
        self.assertFalse(note.is_read)

    def test_open_link_depends_on_role_and_marks_read(self):
        contractor = self.make_user('n-contractor', 'Contractor')
        case = self.make_case(self.tenant, contractor)
        expected = {
            self.tenant: reverse('my_reports') + f'#case-{case.pk}',
            contractor: reverse('case_update', args=[case.pk]),
            self.officer: reverse('case_assign', args=[case.pk]),
        }
        for user, url in expected.items():
            note = Notification.objects.create(user=user, case=case, message='Case update')
            self.client.force_login(user)
            response = self.client.post(reverse('notification_open', args=[note.pk]))
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.url, url)
            note.refresh_from_db()
            self.assertTrue(note.is_read)

    def test_unrelated_contractor_link_stays_on_notifications_page(self):
        other = self.make_user('n-other-contractor', 'Contractor')
        case = self.make_case(self.tenant, self.make_user('n-real-contractor', 'Contractor'))
        note = Notification.objects.create(user=other, case=case, message='stray')
        self.client.force_login(other)
        response = self.client.post(reverse('notification_open', args=[note.pk]))
        self.assertEqual(response.url, reverse('notifications'))

    def test_history_is_paginated_and_unread_filter_works(self):
        for number in range(25):
            Notification.objects.create(user=self.tenant, message=f'item {number}', is_read=number < 5)
        self.client.force_login(self.tenant)
        self.assertEqual(len(self.client.get(reverse('notifications')).context['items']), 20)
        self.assertEqual(len(self.client.get(reverse('notifications') + '?page=2').context['items']), 5)
        unread = self.client.get(reverse('notifications') + '?show=unread')
        self.assertEqual(unread.context['page'].paginator.count, 20)

    def test_completion_notification_has_its_own_title(self):
        contractor = self.make_user('n-done-contractor', 'Contractor')
        case = self.make_case(self.tenant, contractor)
        change_status(case, 'in_progress', contractor)
        change_status(case, 'completed', contractor)
        titles = set(Notification.objects.filter(user=self.tenant, case=case).values_list('title', flat=True))
        self.assertIn('Repair completed', titles)
        self.assertTrue(Notification.objects.filter(user=self.officer, case=case, title='Repair completed').exists())


# ---------------------------------------------------------------------------
# Email and failure handling
# ---------------------------------------------------------------------------

class EmailSafetyTests(Member3TestBase):
    def test_email_failure_does_not_break_report_submission(self):
        tenant = self.make_user('e-tenant', 'Tenant')
        self.client.force_login(tenant)
        with patch('repairs.notifications.EmailMessage.send', side_effect=OSError('SMTP down')), \
                self.assertLogs('repairs.notifications', level='WARNING'):
            response = self.client.post(reverse('report_create'), {
                'description': 'Broken boiler', 'severity': 'emergency',
            })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Report.objects.count(), 1)
        self.assertTrue(Notification.objects.filter(user=tenant).exists())
        self.assertEqual(NotificationDelivery.objects.get(user=tenant, channel='email').status, 'failed')

    def test_notification_crash_does_not_break_report_submission(self):
        tenant = self.make_user('e-tenant-2', 'Tenant')
        self.client.force_login(tenant)
        with patch('repairs.views.notify_report_submitted', side_effect=RuntimeError('boom')), \
                self.assertLogs('repairs.views', level='ERROR'):
            response = self.client.post(reverse('report_create'), {
                'description': 'Broken window', 'severity': 'routine',
            })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Case.objects.count(), 1)

    def test_notification_crash_does_not_undo_a_status_change(self):
        tenant = self.make_user('e-tenant-3', 'Tenant')
        contractor = self.make_user('e-contractor', 'Contractor')
        case = self.make_case(tenant, contractor)
        with patch('repairs.signals.notify_status_changed', side_effect=RuntimeError('boom')), \
                self.assertLogs('repairs.signals', level='ERROR'):
            change_status(case, 'in_progress', contractor)
        case.refresh_from_db()
        self.assertEqual(case.status, 'in_progress')
        self.assertTrue(AuditLog.objects.filter(case=case, action='Status changed to in_progress').exists())

    def test_assignment_emails_tenant_and_contractor(self):
        tenant = self.make_user('e-tenant-4', 'Tenant')
        officer = self.make_user('e-officer', 'Housing Officer')
        contractor = self.make_user('e-contractor-2', 'Contractor')
        report = Report.objects.create(tenant=tenant, description='Mould', severity='routine')
        case = Case.objects.create(report=report)
        self.client.force_login(officer)
        mail.outbox = []
        response = self.client.post(reverse('case_assign', args=[case.pk]), {'contractor': contractor.pk})
        self.assertEqual(response.status_code, 302)
        recipients = sorted(address for message in mail.outbox for address in message.to)
        self.assertEqual(recipients, sorted([tenant.email, contractor.email]))


# ---------------------------------------------------------------------------
# Scheduled reminders use Member 2's deadline engine
# ---------------------------------------------------------------------------

class DeadlineReminderTests(Member3TestBase):
    def setUp(self):
        self.tenant = self.make_user('d-tenant', 'Tenant')
        self.contractor = self.make_user('d-contractor', 'Contractor')
        self.officer = self.make_user('d-officer', 'Housing Officer')

    def case_due_in(self, hours):
        report = Report.objects.create(tenant=self.tenant, description='Leak', severity='emergency')
        return Case.objects.create(
            report=report, contractor=self.contractor, status='assigned',
            deadline_at=timezone.now() + timedelta(hours=hours), deadline_unit=deadlines.HOURS,
        )

    def run_alerts(self, *args):
        out = StringIO()
        call_command('send_alerts', *args, stdout=out, stderr=StringIO())
        return out.getvalue()

    def test_overdue_case_alerts_tenant_contractor_and_staff_once(self):
        case = self.case_due_in(-2)
        self.run_alerts()
        self.run_alerts()   # running again must not create duplicates
        for user in (self.tenant, self.contractor, self.officer):
            notes = Notification.objects.filter(user=user, case=case, title='Repair overdue')
            self.assertEqual(notes.count(), 1, user.username)

    def test_case_close_to_its_deadline_gets_an_approaching_alert(self):
        case = self.case_due_in(2)   # rule set default: at risk within 6 hours
        self.run_alerts()
        self.assertTrue(Notification.objects.filter(
            user=self.tenant, case=case, title='Deadline approaching').exists())

    def test_on_track_and_completed_cases_get_no_alert(self):
        self.case_due_in(24 * 30)
        done = self.case_due_in(-5)
        done.status = 'completed'
        done.save()
        self.run_alerts()
        self.assertFalse(Notification.objects.exists())

    def test_dry_run_sends_nothing(self):
        case = self.case_due_in(-2)
        output = self.run_alerts('--dry-run')
        self.assertIn(f'Would alert case #{case.pk}', output)
        self.assertFalse(Notification.objects.exists())
        self.assertEqual(len(mail.outbox), 0)


# ---------------------------------------------------------------------------
# Role-based access control (server-side checks)
# ---------------------------------------------------------------------------

class AccessControlTests(Member3TestBase):
    def setUp(self):
        self.tenant = self.make_user('a-tenant', 'Tenant')
        self.other_tenant = self.make_user('a-other', 'Tenant')
        self.contractor = self.make_user('a-contractor', 'Contractor')
        self.officer = self.make_user('a-officer', 'Housing Officer')
        self.manager = self.make_user('a-manager', 'Manager')
        self.case = self.make_case(self.tenant, self.contractor)

    def status_for(self, user, url, method='get', data=None):
        self.client.force_login(user)
        return getattr(self.client, method)(url, data or {}).status_code

    def test_anonymous_users_are_sent_to_login(self):
        urls = [
            reverse('home'), reverse('report_create'), reverse('my_reports'),
            reverse('notifications'), reverse('profile'), reverse('case_list'),
            reverse('case_assign', args=[self.case.pk]), reverse('my_cases'),
            reverse('case_update', args=[self.case.pk]), reverse('dashboard'),
            reverse('compliance_csv'), reverse('compliance_rules'),
            reverse('my_report_pdf', args=[self.case.pk]),
            reverse('report_photo', args=[self.case.report.pk]),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(reverse('login'), response.url, url)

    def test_csv_export_is_manager_only(self):
        url = reverse('compliance_csv')
        for user in (self.tenant, self.contractor, self.officer):
            self.assertEqual(self.status_for(user, url), 403, user.username)
        self.client.force_login(self.manager)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/csv'))

    def test_housing_officer_cannot_use_manager_pages(self):
        rule_set = RuleSet.objects.create(name='M3 test rules')
        self.assertEqual(self.status_for(self.officer, reverse('dashboard')), 403)
        self.assertEqual(self.status_for(self.officer, reverse('compliance_rules')), 403)
        self.assertEqual(self.status_for(
            self.officer, reverse('activate_rule_set', args=[rule_set.pk]), 'post'), 403)
        rule_set.refresh_from_db()
        self.assertFalse(rule_set.is_active)

    def test_activating_a_rule_set_needs_post(self):
        rule_set = RuleSet.objects.create(name='M3 test rules 2')
        self.assertEqual(self.status_for(
            self.manager, reverse('activate_rule_set', args=[rule_set.pk])), 405)

    def test_tenant_and_contractor_cannot_use_staff_pages(self):
        for user in (self.tenant, self.contractor):
            self.assertEqual(self.status_for(user, reverse('case_list')), 403)
            self.assertEqual(self.status_for(user, reverse('case_assign', args=[self.case.pk])), 403)

    def test_tenant_cannot_open_contractor_pages(self):
        self.assertEqual(self.status_for(self.tenant, reverse('my_cases')), 403)
        self.assertEqual(self.status_for(self.tenant, reverse('case_update', args=[self.case.pk])), 403)

    def test_contractor_cannot_post_status_for_someone_elses_case(self):
        other_contractor = self.make_user('a-contractor-2', 'Contractor')
        response_code = self.status_for(
            other_contractor, reverse('case_update', args=[self.case.pk]), 'post', {'status': 'in_progress'})
        self.assertEqual(response_code, 404)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, 'assigned')

    def test_tenant_cannot_rate_another_tenants_repair(self):
        self.case.status = 'completed'
        self.case.save()
        code = self.status_for(self.other_tenant, reverse('case_feedback', args=[self.case.pk]),
                               'post', {'rating': '1'})
        self.assertEqual(code, 404)
        self.case.refresh_from_db()
        self.assertIsNone(self.case.rating)

    def test_feedback_needs_post(self):
        self.assertEqual(self.status_for(self.tenant, reverse('case_feedback', args=[self.case.pk])), 405)

    def test_tenant_cannot_read_another_tenants_reports(self):
        self.client.force_login(self.other_tenant)
        response = self.client.get(reverse('my_reports'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, f'Report #{self.case.report.pk}')

    def test_assign_form_only_accepts_active_contractors(self):
        self.assertFalse(AssignForm(data={'contractor': self.tenant.pk}).is_valid())
        disabled = self.make_user('a-disabled-contractor', 'Contractor')
        disabled.is_active = False
        disabled.save()
        self.assertFalse(AssignForm(data={'contractor': disabled.pk}).is_valid())
        self.assertTrue(AssignForm(data={'contractor': self.contractor.pk}).is_valid())


# ---------------------------------------------------------------------------
# Secure photo uploads and protected photo access
# ---------------------------------------------------------------------------

@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class SecurePhotoTests(Member3TestBase):
    def form(self, photo):
        return ReportForm(data={'description': 'Cracked tile', 'severity': 'routine'}, files={'photo': photo})

    def test_valid_photo_gets_a_random_safe_name(self):
        form = self.form(image_upload('../../my house photo.png'))
        self.assertTrue(form.is_valid(), form.errors)
        name = form.cleaned_data['photo'].name
        self.assertRegex(name, r'^[0-9a-f]{32}\.png$')

    def test_gps_metadata_is_removed(self):
        exif = Image.Exif()
        exif[0x010F] = 'PhoneMakerMarker'
        form = self.form(image_upload('phone.jpg', 'JPEG', exif=exif.tobytes()))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn(b'PhoneMakerMarker', form.cleaned_data['photo'].read())

    def test_gif_renamed_to_png_is_rejected(self):
        upload = image_upload('sneaky.png', 'GIF')
        upload.content_type = 'image/png'   # a browser-supplied type can be faked
        form = self.form(upload)
        self.assertFalse(form.is_valid())
        self.assertIn('photo', form.errors)

    def test_script_named_as_image_is_rejected(self):
        upload = SimpleUploadedFile('photo.jpg', b'<script>alert(1)</script>', content_type='image/jpeg')
        self.assertFalse(self.form(upload).is_valid())

    def test_upload_through_the_site_is_stored_and_protected(self):
        tenant = self.make_user('p-tenant', 'Tenant')
        officer = self.make_user('p-officer', 'Housing Officer')
        other = self.make_user('p-other', 'Tenant')
        self.client.force_login(tenant)
        response = self.client.post(reverse('report_create'), {
            'description': 'Hole in ceiling', 'severity': 'routine',
            'photo': image_upload('ceiling.png'),
        })
        self.assertEqual(response.status_code, 302)
        report = Report.objects.get()
        self.assertTrue(report.photo.name.startswith('reports/'))
        self.assertNotIn('ceiling', report.photo.name)

        url = reverse('report_photo', args=[report.pk])
        owner_view = self.client.get(url)
        self.assertEqual(owner_view.status_code, 200)
        self.assertEqual(owner_view['X-Content-Type-Options'], 'nosniff')
        self.assertIn('sandbox', owner_view['Content-Security-Policy'])
        self.assertTrue(owner_view['Content-Disposition'].startswith('inline'))
        # Read the streamed file through the test client. (Calling .close()
        # directly also closed the test database connection.)
        self.assertTrue(b''.join(owner_view.streaming_content))

        self.client.force_login(officer)
        officer_view = self.client.get(url)
        self.assertEqual(officer_view.status_code, 200)
        self.assertTrue(b''.join(officer_view.streaming_content))
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_rejected_upload_creates_no_report(self):
        tenant = self.make_user('p-tenant-2', 'Tenant')
        self.client.force_login(tenant)
        response = self.client.post(reverse('report_create'), {
            'description': 'Hole in ceiling', 'severity': 'routine',
            'photo': SimpleUploadedFile('x.png', b'not an image', content_type='image/png'),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Report.objects.count(), 0)


# ---------------------------------------------------------------------------
# One complete repair, through the real pages, from report to feedback
# ---------------------------------------------------------------------------

class CompleteWorkflowTests(Member3TestBase):
    def test_report_assign_start_complete_and_feedback(self):
        tenant = self.make_user('w-tenant', 'Tenant')
        officer = self.make_user('w-officer', 'Housing Officer')
        contractor = self.make_user('w-contractor', 'Contractor')

        self.client.force_login(tenant)
        self.assertEqual(self.client.post(reverse('report_create'), {
            'description': 'No hot water', 'severity': 'significant',
        }).status_code, 302)
        case = Case.objects.get()
        self.assertIsNotNone(case.deadline_at)          # Member 2's deadline engine ran

        self.client.force_login(officer)
        self.assertEqual(self.client.post(
            reverse('case_assign', args=[case.pk]), {'contractor': contractor.pk}).status_code, 302)

        self.client.force_login(contractor)
        for status in ('in_progress', 'completed'):
            self.assertEqual(self.client.post(
                reverse('case_update', args=[case.pk]), {'status': status}).status_code, 302)

        self.client.force_login(tenant)
        self.assertEqual(self.client.post(
            reverse('case_feedback', args=[case.pk]), {'rating': '5', 'feedback': 'Quick fix'}).status_code, 302)

        case.refresh_from_db()
        self.assertEqual(case.status, 'completed')
        self.assertEqual(case.rating, 5)
        self.assertIsNotNone(case.completed_at)
        self.assertGreaterEqual(AuditLog.objects.filter(case=case).count(), 6)

        tenant_titles = list(Notification.objects.filter(user=tenant, case=case)
                             .order_by('created_at', 'id').values_list('title', flat=True))
        self.assertEqual(tenant_titles, ['Report received', 'Contractor assigned', 'Status updated', 'Repair completed'])
        self.assertEqual(Notification.objects.filter(user=contractor, case=case).count(), 1)
        self.assertEqual(Notification.objects.filter(user=officer, case=case).count(), 3)
