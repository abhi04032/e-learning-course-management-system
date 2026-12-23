from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from courses.models import Lesson

from .models import Enrollment, LessonProgress

ZERO_PERCENT = Decimal('0.00')
HUNDRED_PERCENT = Decimal('100.00')


def recalculate_progress(enrollment: Enrollment) -> Decimal:
    """
    Centralized helper that recalculates and persists `Enrollment.progress_percent`.

    Formula:
        (completed published lessons / total published lessons) * 100
    rounded with `ROUND_HALF_UP` to 2 decimal places using Decimal arithmetic.

    Also transitions ACTIVE <-> COMPLETED automatically when progress reaches
    or drops below 100.00%, without altering DROPPED enrollments.
    """
    with transaction.atomic():
        locked_enrollment = Enrollment.objects.select_for_update().get(
            pk=enrollment.pk
        )

        total_lessons = Lesson.objects.filter(
            module__course_id=locked_enrollment.course_id,
            module__is_published=True,
            is_published=True,
        ).count()

        if total_lessons == 0:
            percent = ZERO_PERCENT
        else:
            completed_lessons = LessonProgress.objects.filter(
                enrollment_id=locked_enrollment.pk,
                is_completed=True,
                lesson__module__course_id=locked_enrollment.course_id,
                lesson__module__is_published=True,
                lesson__is_published=True,
            ).count()
            percent = (
                Decimal(completed_lessons) * HUNDRED_PERCENT / Decimal(total_lessons)
            ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if percent > HUNDRED_PERCENT:
                percent = HUNDRED_PERCENT

        locked_enrollment.progress_percent = percent

        if locked_enrollment.status != Enrollment.Status.DROPPED:
            if total_lessons > 0 and percent == HUNDRED_PERCENT:
                locked_enrollment.status = Enrollment.Status.COMPLETED
                if locked_enrollment.completed_at is None:
                    locked_enrollment.completed_at = timezone.now()
            elif locked_enrollment.status == Enrollment.Status.COMPLETED:
                locked_enrollment.status = Enrollment.Status.ACTIVE
                locked_enrollment.completed_at = None

        locked_enrollment.save(
            update_fields=['progress_percent', 'status', 'completed_at', 'updated_at']
        )

        # Keep caller's in-memory instance synchronized
        enrollment.progress_percent = locked_enrollment.progress_percent
        enrollment.status = locked_enrollment.status
        enrollment.completed_at = locked_enrollment.completed_at
        enrollment.updated_at = locked_enrollment.updated_at

        return percent


def set_lesson_completion(
    enrollment: Enrollment,
    lesson: Lesson,
    is_completed: bool,
) -> LessonProgress:
    """
    Mark a lesson completed or reopened for an enrollment and recalculate
    course progress atomically through `recalculate_progress()`.
    """
    with transaction.atomic():
        if lesson.module.course_id != enrollment.course_id:
            raise ValidationError(
                {
                    'lesson': (
                        'The selected lesson does not belong to the '
                        'enrolled course.'
                    )
                }
            )

        progress, _ = LessonProgress.objects.get_or_create(
            enrollment=enrollment,
            lesson=lesson,
        )
        progress.is_completed = is_completed
        progress.completed_at = timezone.now() if is_completed else None
        progress.full_clean()
        progress.save()

        recalculate_progress(enrollment)
        return progress
