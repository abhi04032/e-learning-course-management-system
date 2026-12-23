from django.contrib import admin

from .models import Enrollment, LessonProgress


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'course',
        'status',
        'progress_percent',
        'enrolled_at',
        'completed_at',
        'updated_at',
    )
    list_select_related = ('student', 'course', 'course__category')
    list_filter = ('status', 'course', 'enrolled_at')
    search_fields = (
        'student__username',
        'student__email',
        'course__course_code',
        'course__title',
    )
    readonly_fields = (
        'progress_percent',
        'enrolled_at',
        'completed_at',
        'updated_at',
    )
    ordering = ('-enrolled_at',)


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = (
        'enrollment',
        'lesson',
        'is_completed',
        'completed_at',
        'last_accessed_at',
    )
    list_select_related = (
        'enrollment',
        'enrollment__student',
        'enrollment__course',
        'lesson',
        'lesson__module',
    )
    list_filter = ('is_completed', 'enrollment__course', 'completed_at')
    search_fields = (
        'enrollment__student__username',
        'enrollment__student__email',
        'enrollment__course__course_code',
        'lesson__title',
    )
    readonly_fields = ('last_accessed_at',)
    ordering = ('enrollment', 'lesson__module__order_index', 'lesson__order_index')
