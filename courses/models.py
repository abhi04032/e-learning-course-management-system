from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify

from core.models import TimeStampedModel


class Category(TimeStampedModel):
    """Subject category used to classify courses in the LMS catalog."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'categories'
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def clean(self) -> None:
        super().clean()
        if not self.slug and self.name:
            self.slug = slugify(self.name)

    def __str__(self) -> str:
        return self.name


class Course(TimeStampedModel):
    """
    Master course catalog record aligned with PRD.md and DATABASE_DESIGN.md.

    Note: Pricing is intentionally excluded because commercial payments are
    out of scope in PRD Section 5.2. `thumbnail_path` uses a string path so
    Pillow/media-upload infrastructure is not required yet.
    """

    class Level(models.TextChoices):
        BEGINNER = 'BEGINNER', 'Beginner'
        INTERMEDIATE = 'INTERMEDIATE', 'Intermediate'
        ADVANCED = 'ADVANCED', 'Advanced'

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        PUBLISHED = 'PUBLISHED', 'Published'
        ARCHIVED = 'ARCHIVED', 'Archived'

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='courses',
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='courses_taught',
    )
    course_code = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField()
    level = models.CharField(
        max_length=20,
        choices=Level.choices,
        default=Level.BEGINNER,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    duration_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    thumbnail_path = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Optional relative path or URL (image uploads configured later).',
    )

    class Meta:
        db_table = 'courses'
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
        ordering = ['course_code']
        indexes = [
            models.Index(
                fields=['status', 'category'],
                name='idx_courses_status_cat',
            ),
            models.Index(
                fields=['instructor', 'status'],
                name='idx_courses_instr_status',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_hours__gte=Decimal('0.00')),
                name='chk_courses_duration_nonneg',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.slug and self.title:
            self.slug = slugify(self.title)
        if self.instructor_id:
            allowed_roles = {'ADMIN', 'INSTRUCTOR'}
            if self.instructor.role not in allowed_roles:
                raise ValidationError(
                    {
                        'instructor': (
                            'Only users with the ADMIN or INSTRUCTOR role '
                            'can be assigned as course instructor.'
                        )
                    }
                )

    def __str__(self) -> str:
        return f"{self.course_code} - {self.title}"


class Module(TimeStampedModel):
    """Ordered curriculum section belonging to a course."""

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='modules',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order_index = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    is_published = models.BooleanField(default=True)

    class Meta:
        db_table = 'modules'
        verbose_name = 'Module'
        verbose_name_plural = 'Modules'
        ordering = ['course', 'order_index']
        constraints = [
            models.UniqueConstraint(
                fields=['course', 'order_index'],
                name='uq_modules_course_order',
            ),
        ]

    def __str__(self) -> str:
        return f"{self.course.course_code} | M{self.order_index}: {self.title}"


class Lesson(TimeStampedModel):
    """Individual learning unit belonging to a course module."""

    class LessonType(models.TextChoices):
        TEXT = 'TEXT', 'Text'
        VIDEO_LINK = 'VIDEO_LINK', 'Video Link'
        DOCUMENT = 'DOCUMENT', 'Document'

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name='lessons',
    )
    title = models.CharField(max_length=200)
    lesson_type = models.CharField(
        max_length=20,
        choices=LessonType.choices,
        default=LessonType.TEXT,
    )
    content = models.TextField(blank=True)
    video_url = models.URLField(max_length=500, blank=True, default='')
    attachment_path = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Optional relative path for validated PDF/PPTX/DOCX/TXT attachment.',
    )
    duration_minutes = models.PositiveIntegerField(default=0)
    order_index = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    is_published = models.BooleanField(default=True)

    class Meta:
        db_table = 'lessons'
        verbose_name = 'Lesson'
        verbose_name_plural = 'Lessons'
        ordering = ['module', 'order_index']
        indexes = [
            models.Index(
                fields=['module', 'is_published'],
                name='idx_lessons_module_pub',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['module', 'order_index'],
                name='uq_lessons_module_order',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}
        if self.lesson_type == self.LessonType.VIDEO_LINK and not self.video_url:
            errors['video_url'] = 'Video URL is required for VIDEO_LINK lessons.'
        elif (
            self.lesson_type == self.LessonType.DOCUMENT
            and not self.attachment_path
        ):
            errors['attachment_path'] = (
                'Attachment path is required for DOCUMENT lessons.'
            )
        elif (
            self.lesson_type == self.LessonType.TEXT
            and not self.content.strip()
        ):
            errors['content'] = 'Lesson content is required for TEXT lessons.'
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"M{self.module.order_index}.L{self.order_index}: {self.title}"
