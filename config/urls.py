from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('courses/', include('courses.urls')),
    path('instructor/', include('courses.instructor_urls')),
    path('admin-portal/analytics/', include('analytics.urls')),
    path('admin-portal/reports/', include('reports_excel.urls')),
    path('admin-portal/', include('core.admin_urls')),
    path('', include('enrollments.urls')),
    path('', include('assessments.urls')),
]

handler403 = 'core.views.custom_403'
handler404 = 'core.views.custom_404'
