from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class User(AbstractUser):
    """
    Custom LMS user model extending Django's built-in AbstractUser.

    Preserves all standard Django authentication, password hashing,
    permissions, groups, and Admin compatibility while adding a `role`
    field for Admin / Instructor / Student access control and enforcing
    unique email addresses.
    """

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        INSTRUCTOR = 'INSTRUCTOR', 'Instructor'
        STUDENT = 'STUDENT', 'Student'

    email = models.EmailField(
        unique=True,
        max_length=254,
        verbose_name='email address',
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )

    REQUIRED_FIELDS = ['email']

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(
                fields=['role', 'is_active'],
                name='idx_users_role_active',
            ),
        ]

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN

    @property
    def is_instructor(self) -> bool:
        return self.role == self.Role.INSTRUCTOR

    @property
    def is_student(self) -> bool:
        return self.role == self.Role.STUDENT

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"


phone_number_validator = RegexValidator(
    regex=r'^\+?[0-9\s\-()]{7,20}$',
    message='Enter a valid phone number (7-20 digits; +, spaces, dashes, and parentheses allowed).',
)


class UserProfile(TimeStampedModel):
    """
    Extended profile data linked one-to-one with the custom LMS User model.

    Inherits `created_at` and `updated_at` from `core.models.TimeStampedModel`.
    `profile_picture` is stored as a relative path/URL string so the app does
    not require Pillow or media-upload infrastructure during early development.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[phone_number_validator],
    )
    profile_picture = models.CharField(
        max_length=255,
        blank=True,
        help_text='Optional relative path or URL (image uploads configured later).',
    )
    bio = models.TextField(
        max_length=1000,
        blank=True,
    )
    date_of_birth = models.DateField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = 'user_profiles'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def clean(self) -> None:
        super().clean()
        if self.date_of_birth and self.date_of_birth > timezone.localdate():
            raise ValidationError(
                {'date_of_birth': 'Date of birth cannot be in the future.'}
            )

    def __str__(self) -> str:
        return f"Profile of {self.user.username}"
