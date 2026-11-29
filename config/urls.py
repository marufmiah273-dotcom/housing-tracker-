from django.contrib import admin
from django.urls import path, include
from repairs import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', views.home, name='home'),
    path('report/new/', views.report_create, name='report_create'),
    path('report/done/', views.report_done, name='report_done'),
    path('cases/', views.case_list, name='case_list'),
    path('cases/<int:case_id>/assign/', views.case_assign, name='case_assign'),
    path('my-cases/', views.my_cases, name='my_cases'),
    path('my-cases/<int:case_id>/update/', views.case_update, name='case_update'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/compliance-report.csv', views.compliance_csv, name='compliance_csv'),
    path('compliance/rules/', views.compliance_rules, name='compliance_rules'),
    path('compliance/rules/<int:rule_set_id>/activate/', views.activate_rule_set, name='activate_rule_set'),
    path('terms/', views.terms, name='terms'),
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/read-all/', views.notifications_read_all, name='notifications_read_all'),
    path('notifications/<int:notification_id>/read/', views.notification_read, name='notification_read'),
    path('notifications/<int:notification_id>/open/', views.notification_open, name='notification_open'),
    path('my-reports/', views.my_reports, name='my_reports'),
    path('my-reports/<int:case_id>/feedback/', views.case_feedback, name='case_feedback'),
    path('my-reports/<int:case_id>/pdf/', views.my_report_pdf, name='my_report_pdf'),
    path('profile/', views.profile, name='profile'),
    path('files/reports/<int:report_id>/photo/', views.report_photo, name='report_photo'),
]
handler403 = 'repairs.views.permission_denied'
handler404 = 'repairs.views.page_not_found'
