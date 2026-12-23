from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Enrollment(models.Model):
    """
    Student-to-course enrollment junction model aligned with DATABASE_DESIGN.md.

    Uses `enrolled_at` (creation timestamp), `completed_at`, and `updated_at`
    directly instead of inheriting `TimeStampedModel` to avoid duplicating
    timestamp columns. `progress_percent` is a cached value updated strictly
    through `enrollments.services.recalculate_progress()`.
    """

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        COMPLETED = 'COMPLETED', 'Completed'
        DROPPED = 'DROPPED', 'Dropped'

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='enrollments',
    )
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.PROTECT,
        related_name='enrollments',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    progress_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00')),
        ],
    )
    enrolled_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'enrollments'
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(
                fields=['course', 'status'],
                name='idx_enrollments_course_status',
            ),
            models.Index(
                fields=['student', 'status'],
                name='idx_enrollments_student_status',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'course'],
                name='uq_enrollments_student_course',
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(progress_percent__gte=Decimal('0.00'))
                    & models.Q(progress_percent__lte=Decimal('100.00'))
                ),
                name='chk_enrollments_progress_range',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.student_id and self.student.role != 'STUDENT':
            raise ValidationError(
                {'student': 'Only users with the STUDENT role can enroll in courses.'}
            )

    def __str__(self) -> str:
        return f"{self.student.username} -> {self.course.course_code} ({self.status})"


class LessonProgress(models.Model):
    """
    Tracks lesson completion per enrollment (DATABASE_DESIGN.md Section 9.8).

    Uses `completed_at` and `last_accessed_at` directly without duplicating
    `TimeStampedModel` columns.
    """

    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='lesson_progress',
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='progress_records',
    )
    is_completed = models.BooleanField(default=False, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'lesson_progress'
        verbose_name = 'Lesson Progress'
        verbose_name_plural = 'Lesson Progress Records'
        ordering = [
            'enrollment',
            'lesson__module__order_index',
            'lesson__order_index',
        ]
        indexes = [
            models.Index(
                fields=['enrollment', 'is_completed'],
                name='idx_lesson_prog_enr_comp',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['enrollment', 'lesson'],
                name='uq_lesson_progress_enr_lesson',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.enrollment_id and self.lesson_id:
            if self.lesson.module.course_id != self.enrollment.course_id:
                raise ValidationError(
                    {
                        'lesson': (
                            'The selected lesson does not belong to the '
                            'enrolled course.'
                        )
                    }
                )

    def __str__(self) -> str:
        state = 'Completed' if self.is_completed else 'In Progress'
        return f"{self.enrollment.student.username} | {self.lesson} ({state})"
