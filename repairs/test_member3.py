from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Case, Notification, NotificationDelivery, Profile, Report
from .notifications import notify_case_alert, notify_user


class Member3TestBase(TestCase):
    def make_user(self, username, role, email=None, password='StrongPass123!'):
        user = User.objects.create_user(username, password=password, email=email or f'{username}@example.test')
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
        return user

    def make_case(self, tenant=None, contractor=None):
        tenant = tenant or self.make_user('tenant-a', 'Tenant')
        report = Report.objects.create(tenant=tenant, description='Leaking tap', severity='routine')
        return Case.objects.create(report=report, contractor=contractor, status='assigned')

    @staticmethod
    def png_upload(name='repair.png'):
        image = Image.new('RGB', (2, 2), 'red')
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


class ProtectedPhotoTests(Member3TestBase):
    def test_tenant_can_view_own_photo(self):
        tenant = self.make_user('photo-owner', 'Tenant')
        report = Report.objects.create(tenant=tenant, description='Photo repair', severity='routine', photo=self.png_upload())
        self.client.force_login(tenant)
        response = self.client.get(reverse('report_photo', args=[report.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'private, no-store')

    def test_other_tenant_cannot_view_photo(self):
        owner = self.make_user('photo-owner2', 'Tenant')
        other = self.make_user('photo-other', 'Tenant')
        report = Report.objects.create(tenant=owner, description='Photo repair', severity='routine', photo=self.png_upload())
        Case.objects.create(report=report)
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('report_photo', args=[report.pk])).status_code, 403)

    def test_unassigned_contractor_cannot_view_photo(self):
        owner = self.make_user('photo-owner3', 'Tenant')
        contractor = self.make_user('contractor-other', 'Contractor')
        report = Report.objects.create(tenant=owner, description='Photo repair', severity='routine', photo=self.png_upload())
        Case.objects.create(report=report)
        self.client.force_login(contractor)
        self.assertEqual(self.client.get(reverse('report_photo', args=[report.pk])).status_code, 403)

    def test_assigned_contractor_can_view_photo(self):
        owner = self.make_user('photo-owner4', 'Tenant')
        contractor = self.make_user('contractor-assigned', 'Contractor')
        report = Report.objects.create(tenant=owner, description='Photo repair', severity='routine', photo=self.png_upload())
        Case.objects.create(report=report, contractor=contractor)
        self.client.force_login(contractor)
        self.assertEqual(self.client.get(reverse('report_photo', args=[report.pk])).status_code, 200)


class NotificationPreferenceTests(Member3TestBase):
    def test_app_preference_disables_in_app_alert(self):
        user = self.make_user('no-app', 'Tenant')
        Profile.objects.create(user=user, app_alerts=False)
        self.assertFalse(notify_user(user, 'Test preference message'))
        self.assertFalse(Notification.objects.filter(user=user).exists())

    def test_email_preference_disables_email(self):
        from django.core import mail
        user = self.make_user('no-email', 'Tenant')
        Profile.objects.create(user=user, email_updates=False)
        notify_user(user, 'Test preference message', email_subject='Test')
        self.assertEqual(len(mail.outbox), 0)

    def test_duplicate_case_alert_is_not_created(self):
        case = self.make_case()
        notify_case_alert(case, 'AT RISK')
        notify_case_alert(case, 'AT RISK')
        self.assertEqual(Notification.objects.filter(case=case, message__contains='at risk').count(), 1)

    def test_overdue_transition_has_distinct_alert(self):
        case = self.make_case()
        notify_case_alert(case, 'AT RISK')
        notify_case_alert(case, 'OVERDUE')
        self.assertEqual(Notification.objects.filter(case=case).count(), 2)


class PdfAndRoleSecurityTests(Member3TestBase):
    def test_tenant_cannot_download_another_tenants_pdf(self):
        owner = self.make_user('pdf-owner', 'Tenant')
        other = self.make_user('pdf-other', 'Tenant')
        case = self.make_case(owner)
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('my_report_pdf', args=[case.pk])).status_code, 404)

    def test_non_staff_cannot_access_django_admin(self):
        tenant = self.make_user('admin-tenant', 'Tenant')
        self.client.force_login(tenant)
        self.assertEqual(self.client.get('/admin/').status_code, 302)

    def test_contractor_cannot_update_unassigned_case(self):
        contractor = self.make_user('case-contractor', 'Contractor')
        other_contractor = self.make_user('case-other-contractor', 'Contractor')
        case = self.make_case(contractor=other_contractor)
        self.client.force_login(contractor)
        self.assertEqual(self.client.get(reverse('case_update', args=[case.pk])).status_code, 404)


class UploadValidationTests(Member3TestBase):
    def test_large_image_is_rejected(self):
        from .forms import ReportForm
        valid_png = self.png_upload().read()
        oversized = SimpleUploadedFile('large.png', valid_png + (b'0' * (5 * 1024 * 1024 + 1)), content_type='image/png')
        form = ReportForm(data={'description': 'Broken window', 'severity': 'routine'}, files={'photo': oversized})
        self.assertFalse(form.is_valid())
        self.assertIn('photo', form.errors)

    def test_non_image_upload_is_rejected(self):
        from .forms import ReportForm
        invalid = SimpleUploadedFile('fake.jpg', b'not really an image', content_type='image/jpeg')
        form = ReportForm(data={'description': 'Broken window', 'severity': 'routine'}, files={'photo': invalid})
        self.assertFalse(form.is_valid())
        self.assertIn('photo', form.errors)


class NotificationIsolationTests(Member3TestBase):
    def test_user_sees_only_their_own_notifications(self):
        one = self.make_user('notice-one', 'Tenant')
        two = self.make_user('notice-two', 'Tenant')
        Notification.objects.create(user=one, message='Private notice')
        Notification.objects.create(user=two, message='Other private notice')
        self.client.force_login(one)
        response = self.client.get(reverse('notifications'))
        self.assertContains(response, 'Private notice')
        self.assertNotContains(response, 'Other private notice')

    def test_anonymous_photo_request_requires_login(self):
        owner = self.make_user('anonymous-photo-owner', 'Tenant')
        report = Report.objects.create(tenant=owner, description='Photo repair', severity='routine', photo=self.png_upload())
        self.assertEqual(self.client.get(reverse('report_photo', args=[report.pk])).status_code, 302)


class RoleSubmissionTests(Member3TestBase):
    def test_contractor_cannot_submit_tenant_repair_report(self):
        contractor = self.make_user('submit-contractor', 'Contractor')
        self.client.force_login(contractor)
        self.assertEqual(self.client.get(reverse('report_create')).status_code, 403)


class WorkflowNotificationTests(Member3TestBase):
    def test_starting_work_notifies_tenant_and_staff_not_other_tenant(self):
        from .workflow import change_status
        tenant = self.make_user('workflow-tenant', 'Tenant')
        contractor = self.make_user('workflow-contractor', 'Contractor')
        officer = self.make_user('workflow-officer', 'Housing Officer')
        other = self.make_user('workflow-other-tenant', 'Tenant')
        case = self.make_case(tenant, contractor)
        change_status(case, 'in_progress', contractor)
        self.assertTrue(Notification.objects.filter(user=tenant, case=case, message__contains='In Progress').exists())
        self.assertTrue(Notification.objects.filter(user=officer, case=case).exists())
        self.assertFalse(Notification.objects.filter(user=other, case=case).exists())
        self.assertFalse(Notification.objects.filter(user=contractor, case=case).exists())

    def test_assignment_alert_targets_tenant_and_assigned_contractor(self):
        from .workflow import change_status
        tenant = self.make_user('assignment-tenant', 'Tenant')
        officer = self.make_user('assignment-officer', 'Housing Officer')
        contractor = self.make_user('assignment-contractor', 'Contractor')
        case = self.make_case(tenant)
        change_status(case, 'assigned', officer, contractor=contractor)
        self.assertTrue(Notification.objects.filter(user=tenant, case=case).exists())
        self.assertTrue(Notification.objects.filter(user=contractor, case=case).exists())


class FinalRegressionTests(Member3TestBase):
    def test_contractor_navigation_hides_tenant_links(self):
        contractor = self.make_user('nav-contractor-final', 'Contractor')
        self.client.force_login(contractor)
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, reverse('report_create'))
        self.assertNotContains(response, reverse('my_reports'))
        self.assertContains(response, reverse('my_cases'))

    def test_django_staff_home_hides_tenant_actions(self):
        admin_user = User.objects.create_superuser('nav-admin-final', 'admin@example.test', 'StrongPass123!')
        self.client.force_login(admin_user)
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, reverse('report_create'))
        self.assertNotContains(response, reverse('my_reports'))

    def test_housing_officer_home_hides_tenant_actions(self):
        officer = self.make_user('nav-officer-final', 'Housing Officer')
        self.client.force_login(officer)
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, reverse('report_create'))
        self.assertNotContains(response, reverse('my_reports'))
        self.assertContains(response, reverse('case_list'))

    def test_manager_home_hides_tenant_actions(self):
        manager = self.make_user('nav-manager-final', 'Manager')
        self.client.force_login(manager)
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, reverse('report_create'))
        self.assertNotContains(response, reverse('my_reports'))
        self.assertContains(response, reverse('dashboard'))

    def test_tenant_navigation_retains_tenant_actions(self):
        tenant = self.make_user('nav-tenant-final', 'Tenant')
        self.client.force_login(tenant)
        response = self.client.get(reverse('home'))
        self.assertContains(response, reverse('report_create'))
        self.assertContains(response, reverse('my_reports'))

    def test_repeated_event_deduplicates_app_and_email(self):
        from unittest.mock import patch
        user = self.make_user('dedupe-all-final', 'Tenant')
        case = self.make_case(user)
        with patch('repairs.notifications.EmailMessage.send', return_value=1) as send:
            notify_user(user, 'Repair update', case, email_subject='Update', email_body='Body', event_key='case-event-1')
            notify_user(user, 'Repair update', case, email_subject='Update', email_body='Body', event_key='case-event-1')
        self.assertEqual(Notification.objects.filter(user=user, case=case, message='Repair update').count(), 1)
        self.assertEqual(send.call_count, 1)
        self.assertEqual(NotificationDelivery.objects.filter(user=user, event_key=__import__('hashlib').sha256(b'case-event-1').hexdigest(), status='sent').count(), 2)

    def test_failed_email_can_retry_and_success_is_not_resent(self):
        from unittest.mock import patch
        user = self.make_user('email-retry-final', 'Tenant')
        case = self.make_case(user)
        with patch('repairs.notifications.EmailMessage.send', side_effect=[OSError('temporary SMTP failure'), 1]) as send:
            notify_user(user, 'Retry update', case, email_subject='Retry', event_key='retry-event')
            row = NotificationDelivery.objects.get(user=user, channel='email')
            self.assertEqual(row.status, 'failed')
            self.assertEqual(row.attempts, 1)
            notify_user(user, 'Retry update', case, email_subject='Retry', event_key='retry-event')
            notify_user(user, 'Retry update', case, email_subject='Retry', event_key='retry-event')
        row.refresh_from_db()
        self.assertEqual(row.status, 'sent')
        self.assertEqual(row.attempts, 2)
        self.assertEqual(send.call_count, 2)

    def test_email_preference_prevents_delivery_record(self):
        from unittest.mock import patch
        user = self.make_user('email-off-final', 'Tenant')
        Profile.objects.create(user=user, email_updates=False)
        with patch('repairs.notifications.EmailMessage.send') as send:
            notify_user(user, 'No email', email_subject='Disabled', event_key='disabled-event')
        send.assert_not_called()
        self.assertFalse(NotificationDelivery.objects.filter(user=user, channel='email').exists())


    def test_legacy_in_app_notification_is_adopted_not_duplicated(self):
        user = self.make_user('legacy-dedupe-final', 'Tenant')
        case = self.make_case(user)
        message = f'Case #{case.pk} is at risk. Deadline: {case.deadline_at or case.deadline}.'
        Notification.objects.create(user=user, case=case, message=message)
        notify_case_alert(case, 'AT RISK')
        self.assertEqual(Notification.objects.filter(user=user, case=case, message=message).count(), 1)

    def test_production_secret_validation_rejects_placeholder_and_accepts_strong_key(self):
        from django.core.exceptions import ImproperlyConfigured
        from .security import validate_production_secret_key
        with self.assertRaises(ImproperlyConfigured):
            validate_production_secret_key('dev-only-change-this-secret-key', False)
        with self.assertRaises(ImproperlyConfigured):
            validate_production_secret_key('short-key', False)
        validate_production_secret_key('a-long-random-looking-production-key-0123456789-XYZ', False)

    def test_production_host_validation_rejects_wildcard(self):
        from django.core.exceptions import ImproperlyConfigured
        from .security import validate_production_hosts
        with self.assertRaises(ImproperlyConfigured):
            validate_production_hosts(['*'], False)
        validate_production_hosts(['tracker.example.org'], False)


class FailedEmailRetryCommandTests(Member3TestBase):
    def test_retry_command_sends_failed_email_once_and_records_success(self):
        from unittest.mock import patch
        from django.core.management import call_command
        from .notifications import retry_failed_email_deliveries
        user = self.make_user('retry-command-final', 'Tenant')
        with patch('repairs.notifications.EmailMessage.send', side_effect=OSError('temporary')):
            notify_user(user, 'Command retry', email_subject='Subject', email_body='Body', event_key='command-retry-event')
        row = NotificationDelivery.objects.get(user=user, channel='email')
        self.assertEqual(row.status, 'failed')
        with patch('repairs.notifications.EmailMessage.send', return_value=1) as send:
            call_command('retry_failed_notifications')
            self.assertEqual(retry_failed_email_deliveries(), 0)
        row.refresh_from_db()
        self.assertEqual(row.status, 'sent')
        self.assertEqual(send.call_count, 1)

    def test_retry_command_respects_email_preference(self):
        from unittest.mock import patch
        from django.core.management import call_command
        user = self.make_user('retry-disabled-final', 'Tenant')
        profile = Profile.objects.create(user=user, email_updates=True)
        with patch('repairs.notifications.EmailMessage.send', side_effect=OSError('temporary')):
            notify_user(user, 'Disabled retry', email_subject='Subject', event_key='disabled-retry-event')
        profile.email_updates = False
        profile.save(update_fields=['email_updates'])
        with patch('repairs.notifications.EmailMessage.send') as send:
            call_command('retry_failed_notifications')
        send.assert_not_called()
        self.assertEqual(NotificationDelivery.objects.get(user=user, channel='email').status, 'failed')
