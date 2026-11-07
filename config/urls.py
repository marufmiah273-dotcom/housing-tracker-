from django.conf import settings
from django.conf.urls.static import static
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
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)