from django.contrib import admin

from .models import Category, Course, Lesson, Module


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        'course_code',
        'title',
        'category',
        'instructor',
        'level',
        'status',
        'duration_hours',
        'created_at',
        'updated_at',
    )
    list_select_related = ('category', 'instructor')
    list_filter = ('status', 'level', 'category', 'created_at')
    search_fields = (
        'course_code',
        'title',
        'slug',
        'category__name',
        'instructor__username',
        'instructor__email',
    )
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('course_code',)


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'course',
        'order_index',
        'is_published',
        'created_at',
        'updated_at',
    )
    list_select_related = ('course', 'course__category')
    list_filter = ('is_published', 'course', 'created_at')
    search_fields = ('title', 'description', 'course__title', 'course__course_code')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('course', 'order_index')


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'module',
        'lesson_type',
        'duration_minutes',
        'order_index',
        'is_published',
        'created_at',
        'updated_at',
    )
    list_select_related = ('module', 'module__course')
    list_filter = ('lesson_type', 'is_published', 'module__course', 'created_at')
    search_fields = (
        'title',
        'content',
        'module__title',
        'module__course__title',
        'module__course__course_code',
    )
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('module', 'order_index')
