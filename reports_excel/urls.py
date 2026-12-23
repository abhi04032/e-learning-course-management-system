from django.urls import path

from . import views

app_name = 'reports_excel'

urlpatterns = [
    path('', views.report_center, name='report_center'),
    path('download/<slug:report_type>/', views.download_report, name='download'),
]
