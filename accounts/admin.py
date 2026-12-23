from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, UserProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Django Admin configuration for the custom LMS User model."""

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'is_active',
        'is_staff',
    )
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)

    fieldsets = BaseUserAdmin.fieldsets + (
        ('LMS Role', {'fields': ('role',)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('LMS Info', {'fields': ('email', 'role')}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Django Admin configuration for extended LMS user profiles."""

    list_display = (
        'user',
        'get_email',
        'get_role',
        'phone_number',
        'date_of_birth',
        'created_at',
        'updated_at',
    )
    list_select_related = ('user',)
    list_filter = ('user__role', 'created_at', 'updated_at')
    search_fields = ('user__username', 'user__email', 'phone_number')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('user__username',)

    @admin.display(description='Email', ordering='user__email')
    def get_email(self, obj: UserProfile) -> str:
        return obj.user.email

    @admin.display(description='Role', ordering='user__role')
    def get_role(self, obj: UserProfile) -> str:
        return obj.user.get_role_display()
