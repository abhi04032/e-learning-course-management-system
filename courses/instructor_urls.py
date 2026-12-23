from django.urls import path

from assessments import instructor_views as asm_views

from . import instructor_views as crs_views

app_name = 'instructor'

urlpatterns = [
    # Courses
    path('courses/', crs_views.course_list, name='course_list'),
    path('courses/new/', crs_views.course_create, name='course_create'),
    path('courses/<int:pk>/', crs_views.course_detail, name='course_detail'),
    path('courses/<int:pk>/edit/', crs_views.course_edit, name='course_edit'),
    path(
        'courses/<int:pk>/toggle-status/',
        crs_views.course_toggle_status,
        name='course_toggle_status',
    ),
    # Modules
    path(
        'courses/<int:course_pk>/modules/new/',
        crs_views.module_create,
        name='module_create',
    ),
    path('modules/<int:pk>/edit/', crs_views.module_edit, name='module_edit'),
    path('modules/<int:pk>/delete/', crs_views.module_delete, name='module_delete'),
    path('modules/<int:pk>/move/', crs_views.module_move, name='module_move'),
    # Lessons
    path(
        'modules/<int:module_pk>/lessons/new/',
        crs_views.lesson_create,
        name='lesson_create',
    ),
    path('lessons/<int:pk>/edit/', crs_views.lesson_edit, name='lesson_edit'),
    path('lessons/<int:pk>/delete/', crs_views.lesson_delete, name='lesson_delete'),
    path('lessons/<int:pk>/move/', crs_views.lesson_move, name='lesson_move'),
    path(
        'lessons/<int:pk>/toggle-publish/',
        crs_views.lesson_toggle_publish,
        name='lesson_toggle_publish',
    ),
    # Students & Progress
    path('students/', crs_views.student_list, name='student_list'),
    path(
        'students/<int:enrollment_pk>/',
        crs_views.student_detail,
        name='student_detail',
    ),
    # Quizzes & Single-Choice MCQ Questions
    path('quizzes/', asm_views.quiz_list, name='quiz_list'),
    path('quizzes/new/', asm_views.quiz_create, name='quiz_create'),
    path('quizzes/<int:pk>/', asm_views.quiz_detail, name='quiz_detail'),
    path('quizzes/<int:pk>/edit/', asm_views.quiz_edit, name='quiz_edit'),
    path(
        'quizzes/<int:pk>/toggle-publish/',
        asm_views.quiz_toggle_publish,
        name='quiz_toggle_publish',
    ),
    path(
        'quizzes/<int:quiz_pk>/questions/new/',
        asm_views.question_create,
        name='question_create',
    ),
    path(
        'questions/<int:pk>/edit/',
        asm_views.question_edit,
        name='question_edit',
    ),
    path(
        'questions/<int:pk>/delete/',
        asm_views.question_delete,
        name='question_delete',
    ),
    # Assignments & Grading Queue
    path('assignments/', asm_views.assignment_list, name='assignment_list'),
    path('assignments/new/', asm_views.assignment_create, name='assignment_create'),
    path(
        'assignments/<int:pk>/edit/',
        asm_views.assignment_edit,
        name='assignment_edit',
    ),
    path(
        'assignments/<int:pk>/toggle-publish/',
        asm_views.assignment_toggle_publish,
        name='assignment_toggle_publish',
    ),
    path('submissions/', asm_views.submission_list, name='submission_list'),
    path(
        'submissions/<int:pk>/grade/',
        asm_views.submission_grade,
        name='submission_grade',
    ),
]
