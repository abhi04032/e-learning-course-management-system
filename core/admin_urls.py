from django.urls import path

from . import admin_views as views

app_name = 'admin_portal'

urlpatterns = [
    # Users
    path('users/', views.user_list, name='user_list'),
    path('users/<int:pk>/', views.user_detail, name='user_detail'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path(
        'users/<int:pk>/toggle-active/',
        views.user_toggle_active,
        name='user_toggle_active',
    ),
    # Categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/new/', views.category_create, name='category_create'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path(
        'categories/<int:pk>/delete/',
        views.category_delete,
        name='category_delete',
    ),
    # Courses
    path('courses/', views.course_list, name='course_list'),
    path('courses/<int:pk>/', views.course_detail, name='course_detail'),
    path(
        'courses/<int:pk>/toggle-status/',
        views.course_toggle_status,
        name='course_toggle_status',
    ),
    # Enrollments
    path('enrollments/', views.enrollment_list, name='enrollment_list'),
    path(
        'enrollments/<int:pk>/',
        views.enrollment_detail,
        name='enrollment_detail',
    ),
    # Assessments Oversight
    path('assessments/quizzes/', views.quiz_list, name='quiz_list'),
    path(
        'assessments/quizzes/<int:pk>/',
        views.quiz_detail,
        name='quiz_detail',
    ),
    path(
        'assessments/assignments/',
        views.assignment_list,
        name='assignment_list',
    ),
    path(
        'assessments/submissions/',
        views.submission_list,
        name='submission_list',
    ),
]
