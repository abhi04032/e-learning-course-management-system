from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from assessments.models import Assignment, Quiz, QuizAttempt, Submission
from core.permissions import student_required
from core.views import STITCH_COURSE_IMAGES
from courses.models import Course, Lesson, Module

from .models import Enrollment, LessonProgress
from .services import recalculate_progress, set_lesson_completion


@student_required
def student_dashboard(request):
    """
    Full animated Student Dashboard backed strictly by real MySQL ORM data.
    Reproduces design_reference/stitch_saas_e_learning_student_dashboard/
    lumina_lms_student_dashboard without hardcoded fake numbers.
    """
    student = request.user

    enrollments_qs = (
        Enrollment.objects.filter(student=student)
        .select_related('course', 'course__category', 'course__instructor')
        .order_by('-updated_at', '-enrolled_at')
    )
    all_enrollments = list(enrollments_qs)

    enrolled_count = len(all_enrollments)
    completed_courses_count = sum(
        1 for e in all_enrollments if e.status == Enrollment.Status.COMPLETED
    )
    active_course_ids = [
        e.course_id
        for e in all_enrollments
        if e.status in (Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED)
    ]

    completed_lessons_count = LessonProgress.objects.filter(
        enrollment__student=student,
        is_completed=True,
    ).count()

    avg_score_val = (
        QuizAttempt.objects.filter(
            student=student,
            submitted_at__isnull=False,
        ).aggregate(avg=Avg('percentage'))['avg']
    )
    avg_quiz_score = (
        Decimal(str(avg_score_val)).quantize(Decimal('0.1'))
        if avg_score_val is not None
        else Decimal('0.0')
    )

    overall_progress = Decimal('0.0')
    if all_enrollments:
        total_pct = sum(e.progress_percent for e in all_enrollments)
        overall_progress = (total_pct / Decimal(enrolled_count)).quantize(
            Decimal('1')
        )

    # Active learning cards (top 3 non-dropped)
    active_enrollments = [
        e for e in all_enrollments if e.status != Enrollment.Status.DROPPED
    ]
    for idx, enrollment in enumerate(active_enrollments):
        enrollment.fallback_image = STITCH_COURSE_IMAGES[
            idx % len(STITCH_COURSE_IMAGES)
        ]

    # Most recently accessed lesson (for hero Continue Learning banner)
    recent_progress = (
        LessonProgress.objects.filter(
            enrollment__student=student,
            enrollment__status__in=(
                Enrollment.Status.ACTIVE,
                Enrollment.Status.COMPLETED,
            ),
            lesson__is_published=True,
            lesson__module__is_published=True,
        )
        .select_related('enrollment__course', 'lesson', 'lesson__module')
        .order_by('-last_accessed_at')
        .first()
    )
    continue_enrollment = (
        recent_progress.enrollment
        if recent_progress
        else (active_enrollments[0] if active_enrollments else None)
    )
    continue_lesson = recent_progress.lesson if recent_progress else None

    # Recent quiz attempts (submitted)
    recent_quiz_attempts = list(
        QuizAttempt.objects.filter(
            student=student,
            submitted_at__isnull=False,
        )
        .select_related('quiz', 'quiz__course')
        .order_by('-submitted_at')[:4]
    )

    # Upcoming published assignments & quizzes in enrolled courses
    upcoming_assignments = list(
        Assignment.objects.filter(
            course_id__in=active_course_ids,
            is_published=True,
        )
        .select_related('course')
        .order_by('due_date', '-created_at')[:4]
    )
    submission_map = {
        s.assignment_id: s
        for s in Submission.objects.filter(
            student=student,
            assignment_id__in=[a.pk for a in upcoming_assignments],
        )
    }
    for asg in upcoming_assignments:
        asg.student_submission = submission_map.get(asg.pk)

    upcoming_quizzes = list(
        Quiz.objects.filter(
            course_id__in=active_course_ids,
            is_published=True,
        )
        .select_related('course')
        .order_by('available_until', '-created_at')[:3]
    )

    # Recommended courses: published courses student is not enrolled in
    all_enrolled_course_ids = [e.course_id for e in all_enrollments]
    recommended_courses = list(
        Course.objects.filter(status=Course.Status.PUBLISHED)
        .exclude(pk__in=all_enrolled_course_ids)
        .select_related('category', 'instructor')
        .order_by('-created_at')[:3]
    )
    for idx, course in enumerate(recommended_courses):
        course.fallback_image = STITCH_COURSE_IMAGES[
            (idx + 2) % len(STITCH_COURSE_IMAGES)
        ]

    context = {
        'enrolled_count': enrolled_count,
        'completed_courses_count': completed_courses_count,
        'completed_lessons_count': completed_lessons_count,
        'avg_quiz_score': avg_quiz_score,
        'overall_progress': overall_progress,
        'continue_enrollment': continue_enrollment,
        'continue_lesson': continue_lesson,
        'active_enrollments': active_enrollments[:3],
        'recent_quiz_attempts': recent_quiz_attempts,
        'upcoming_assignments': upcoming_assignments,
        'upcoming_quizzes': upcoming_quizzes,
        'recommended_courses': recommended_courses,
    }
    return render(request, 'student/dashboard.html', context)


@student_required
def my_courses(request):
    """Display all courses the logged-in student is enrolled in with search/filter."""
    qs = (
        Enrollment.objects.filter(student=request.user)
        .select_related('course', 'course__category', 'course__instructor')
        .order_by('-updated_at', '-enrolled_at')
    )

    search_query = request.GET.get('q', '').strip()
    active_status = request.GET.get('status', '').strip().upper()

    if search_query:
        qs = qs.filter(
            Q(course__title__icontains=search_query)
            | Q(course__course_code__icontains=search_query)
            | Q(course__description__icontains=search_query)
            | Q(course__instructor__username__icontains=search_query)
            | Q(course__instructor__first_name__icontains=search_query)
            | Q(course__instructor__last_name__icontains=search_query)
        )

    valid_statuses = {choice[0] for choice in Enrollment.Status.choices}
    if active_status in valid_statuses:
        qs = qs.filter(status=active_status)
    else:
        active_status = ''

    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    for idx, enrollment in enumerate(page_obj.object_list):
        enrollment.fallback_image = STITCH_COURSE_IMAGES[
            idx % len(STITCH_COURSE_IMAGES)
        ]

    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'statuses': Enrollment.Status.choices,
        'search_query': search_query,
        'active_status': active_status,
        'query_string': query_params.urlencode(),
        'total_results': paginator.count,
    }
    return render(request, 'student/my_courses.html', context)


@require_POST
@student_required
def enroll(request, slug: str):
    """
    Enroll the logged-in STUDENT into a published course.
    Uses Enrollment model validation + centralized recalculate_progress().
    """
    course = get_object_or_404(
        Course.objects.filter(status=Course.Status.PUBLISHED),
        slug=slug,
    )

    with transaction.atomic():
        existing = Enrollment.objects.filter(
            student=request.user,
            course=course,
        ).first()
        if existing is not None:
            messages.info(
                request,
                f'You are already enrolled in {course.title} '
                f'({existing.get_status_display()}).',
            )
            if existing.status != Enrollment.Status.DROPPED:
                return redirect('enrollments:lesson_player', slug=course.slug)
            return redirect('enrollments:my_courses')

        enrollment = Enrollment(student=request.user, course=course)
        enrollment.full_clean()
        enrollment.save()
        recalculate_progress(enrollment)

    messages.success(
        request,
        f'Successfully enrolled in {course.title}! Ready to start learning.',
    )
    return redirect('enrollments:lesson_player', slug=course.slug)


@student_required
def lesson_player(request, slug: str, lesson_id: int | None = None):
    """
    Student Lesson Player showing ordered published modules & lessons,
    prev/next navigation, completion toggle, and real-time progress bar.

    Blocks students who are not enrolled in the course with HTTP 403.
    """
    published_lessons_qs = Lesson.objects.filter(is_published=True).order_by(
        'order_index'
    )
    published_modules_qs = (
        Module.objects.filter(is_published=True)
        .prefetch_related(Prefetch('lessons', queryset=published_lessons_qs))
        .order_by('order_index')
    )

    course = get_object_or_404(
        Course.objects.select_related('category', 'instructor').prefetch_related(
            Prefetch('modules', queryset=published_modules_qs)
        ),
        slug=slug,
    )

    enrollment = Enrollment.objects.filter(
        student=request.user,
        course=course,
        status__in=(Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED),
    ).first()
    if enrollment is None:
        raise PermissionDenied(
            'You must be enrolled in this course to access its lessons.'
        )

    modules = list(course.modules.all())
    ordered_lessons: list[Lesson] = []
    for mod in modules:
        mod.ordered_lessons = list(mod.lessons.all())
        ordered_lessons.extend(mod.ordered_lessons)

    # Progress lookup map
    progress_rows = LessonProgress.objects.filter(
        enrollment=enrollment,
        lesson_id__in=[l.pk for l in ordered_lessons],
    )
    completed_ids = {p.lesson_id for p in progress_rows if p.is_completed}

    for mod in modules:
        mod.completed_count = sum(
            1 for l in mod.ordered_lessons if l.pk in completed_ids
        )

    current_lesson = None
    prev_lesson = None
    next_lesson = None
    current_is_completed = False

    if ordered_lessons:
        if lesson_id is not None:
            idx = next(
                (i for i, l in enumerate(ordered_lessons) if l.pk == lesson_id),
                None,
            )
            if idx is None:
                raise PermissionDenied(
                    'This lesson is not available in your enrolled course.'
                )
        else:
            # Resume last accessed lesson or first incomplete lesson
            last_accessed = (
                LessonProgress.objects.filter(
                    enrollment=enrollment,
                    lesson_id__in=[l.pk for l in ordered_lessons],
                )
                .order_by('-last_accessed_at')
                .values_list('lesson_id', flat=True)
                .first()
            )
            if last_accessed:
                idx = next(
                    (i for i, l in enumerate(ordered_lessons) if l.pk == last_accessed),
                    0,
                )
            else:
                idx = next(
                    (
                        i
                        for i, l in enumerate(ordered_lessons)
                        if l.pk not in completed_ids
                    ),
                    0,
                )

        current_lesson = ordered_lessons[idx]
        if idx > 0:
            prev_lesson = ordered_lessons[idx - 1]
        if idx + 1 < len(ordered_lessons):
            next_lesson = ordered_lessons[idx + 1]
        current_is_completed = current_lesson.pk in completed_ids

        # Update last_accessed_at safely without altering completion state
        lp, created = LessonProgress.objects.get_or_create(
            enrollment=enrollment,
            lesson=current_lesson,
        )
        if not created:
            lp.save(update_fields=['last_accessed_at'])

    context = {
        'course': course,
        'enrollment': enrollment,
        'modules': modules,
        'current_lesson': current_lesson,
        'current_is_completed': current_is_completed,
        'prev_lesson': prev_lesson,
        'next_lesson': next_lesson,
        'completed_ids': completed_ids,
        'completed_lesson_count': len(completed_ids),
        'total_lesson_count': len(ordered_lessons),
    }
    return render(request, 'student/lesson_player.html', context)


@require_POST
@student_required
def toggle_lesson(request, lesson_id: int):
    """
    Toggle lesson completion strictly via `enrollments.services.set_lesson_completion()`.
    Enforces server-side enrollment authorization before mutating state.
    """
    lesson = get_object_or_404(
        Lesson.objects.select_related('module', 'module__course').filter(
            is_published=True,
            module__is_published=True,
            module__course__status=Course.Status.PUBLISHED,
        ),
        pk=lesson_id,
    )
    course = lesson.module.course

    enrollment = Enrollment.objects.filter(
        student=request.user,
        course=course,
        status__in=(Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED),
    ).first()
    if enrollment is None:
        raise PermissionDenied(
            'You must be enrolled in this course to update lesson progress.'
        )

    action = request.POST.get('action', 'toggle')
    existing = LessonProgress.objects.filter(
        enrollment=enrollment,
        lesson=lesson,
    ).first()

    if action == 'complete':
        target_state = True
    elif action == 'incomplete':
        target_state = False
    else:
        target_state = not (existing.is_completed if existing else False)

    try:
        set_lesson_completion(enrollment, lesson, target_state)
    except ValidationError as exc:
        messages.error(request, str(exc.messages[0]))
        return redirect('enrollments:lesson_player', slug=course.slug)

    if target_state:
        if enrollment.status == Enrollment.Status.COMPLETED:
            messages.success(
                request,
                f'Congratulations! You completed {course.title} (100.00%).',
            )
        else:
            messages.success(
                request,
                f'Marked "{lesson.title}" complete — course progress: '
                f'{enrollment.progress_percent}%.',
            )
    else:
        messages.info(
            request,
            f'Reopened "{lesson.title}" — course progress: '
            f'{enrollment.progress_percent}%.',
        )

    return redirect(
        'enrollments:lesson_player_lesson',
        slug=course.slug,
        lesson_id=lesson.pk,
    )
