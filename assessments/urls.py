from django.urls import path

from . import views

app_name = 'assessments'

urlpatterns = [
    # Student Quizzes
    path('student/quizzes/', views.quiz_list, name='quiz_list'),
    path('student/quizzes/<int:pk>/', views.quiz_detail, name='quiz_detail'),
    path('student/quizzes/<int:pk>/start/', views.quiz_start, name='quiz_start'),
    path(
        'student/attempts/<int:attempt_id>/',
        views.quiz_take,
        name='quiz_take',
    ),
    path(
        'student/attempts/<int:attempt_id>/submit/',
        views.quiz_submit,
        name='quiz_submit',
    ),
    path(
        'student/attempts/<int:attempt_id>/result/',
        views.quiz_result,
        name='quiz_result',
    ),
    # Student Assignments
    path('student/assignments/', views.assignment_list, name='assignment_list'),
    path(
        'student/assignments/<int:pk>/',
        views.assignment_detail,
        name='assignment_detail',
    ),
    path(
        'student/assignments/<int:pk>/submit/',
        views.assignment_submit,
        name='assignment_submit',
    ),
]
