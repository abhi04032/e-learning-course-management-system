from django.contrib import admin

from .models import (
    Assignment,
    Question,
    QuestionOption,
    Quiz,
    QuizAttempt,
    QuizResponse,
    Submission,
)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'course',
        'module',
        'pass_percent',
        'max_attempts',
        'is_published',
        'available_from',
        'available_until',
        'created_at',
    )
    list_select_related = ('course', 'module')
    list_filter = ('is_published', 'course', 'created_at')
    search_fields = ('title', 'instructions', 'course__course_code', 'course__title')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('course', 'title')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('quiz', 'order_index', 'short_text', 'points', 'created_at')
    list_select_related = ('quiz', 'quiz__course')
    list_filter = ('quiz', 'created_at')
    search_fields = ('question_text', 'quiz__title', 'quiz__course__course_code')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('quiz', 'order_index')

    @admin.display(description='Question')
    def short_text(self, obj: Question) -> str:
        return obj.question_text[:60]


@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    list_display = ('question', 'order_index', 'option_text', 'is_correct')
    list_select_related = ('question', 'question__quiz')
    list_filter = ('is_correct', 'question__quiz')
    search_fields = ('option_text', 'question__question_text')
    ordering = ('question', 'order_index')


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'quiz',
        'attempt_number',
        'score_obtained',
        'max_score',
        'percentage',
        'passed',
        'started_at',
        'submitted_at',
    )
    list_select_related = ('student', 'quiz', 'quiz__course')
    list_filter = ('passed', 'quiz', 'started_at', 'submitted_at')
    search_fields = ('student__username', 'student__email', 'quiz__title')
    readonly_fields = (
        'score_obtained',
        'max_score',
        'percentage',
        'passed',
        'started_at',
        'submitted_at',
    )
    ordering = ('-started_at',)


@admin.register(QuizResponse)
class QuizResponseAdmin(admin.ModelAdmin):
    list_display = (
        'attempt',
        'question',
        'selected_option',
        'is_correct',
        'points_awarded',
    )
    list_select_related = ('attempt', 'attempt__student', 'question', 'selected_option')
    list_filter = ('is_correct', 'attempt__quiz')
    search_fields = ('attempt__student__username', 'question__question_text')
    readonly_fields = ('is_correct', 'points_awarded')


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'course',
        'module',
        'max_marks',
        'due_date',
        'is_published',
        'created_at',
    )
    list_select_related = ('course', 'module')
    list_filter = ('is_published', 'course', 'due_date')
    search_fields = ('title', 'instructions', 'course__course_code', 'course__title')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('course', 'title')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'assignment',
        'status',
        'is_late',
        'marks_obtained',
        'graded_by',
        'submitted_at',
        'graded_at',
    )
    list_select_related = ('student', 'assignment', 'assignment__course', 'graded_by')
    list_filter = ('status', 'is_late', 'assignment__course', 'submitted_at')
    search_fields = (
        'student__username',
        'student__email',
        'assignment__title',
        'assignment__course__course_code',
    )
    readonly_fields = ('submitted_at', 'is_late', 'graded_at', 'updated_at')
    ordering = ('-submitted_at',)
