from django.urls import path

from . import views

app_name = 'enrollments'

urlpatterns = [
    path('courses/<slug:slug>/enroll/', views.enroll, name='enroll'),
    path('student/courses/', views.my_courses, name='my_courses'),
    path(
        'student/courses/<slug:slug>/learn/',
        views.lesson_player,
        name='lesson_player',
    ),
    path(
        'student/courses/<slug:slug>/learn/<int:lesson_id>/',
        views.lesson_player,
        name='lesson_player_lesson',
    ),
    path(
        'student/lessons/<int:lesson_id>/toggle/',
        views.toggle_lesson,
        name='toggle_lesson',
    ),
]
