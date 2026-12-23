from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Max, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from assessments.models import Assignment, Quiz, QuizAttempt, Submission
from assessments.services import check_can_manage_course_assessments
from core.permissions import instructor_required
from core.views import STITCH_COURSE_IMAGES
from enrollments.models import Enrollment, LessonProgress

from .instructor_forms import (
    InstructorCourseForm,
    InstructorLessonForm,
    InstructorModuleForm,
)
from .models import Course, Lesson, Module


def _owned_courses_qs(user):
    if user.role == 'ADMIN':
        return Course.objects.all()
    return Course.objects.filter(instructor=user)


def _attach_course_visuals_and_metrics(courses: list[Course]) -> list[Course]:
    for idx, course in enumerate(courses):
        course.fallback_image = STITCH_COURSE_IMAGES[idx % len(STITCH_COURSE_IMAGES)]
        if getattr(course, 'avg_progress', None) is None:
            course.avg_progress = Decimal('0.00')
    return courses


@instructor_required
def dashboard(request):
    """Stitch-faithful Instructor Dashboard backed strictly by live DB queries."""
    owned_qs = _owned_courses_qs(request.user)
    course_ids = list(owned_qs.values_list('pk', flat=True))

    total_courses = len(course_ids)
    published_courses = owned_qs.filter(status=Course.Status.PUBLISHED).count()
    draft_courses = owned_qs.filter(status=Course.Status.DRAFT).count()

    enrollments_qs = Enrollment.objects.filter(course_id__in=course_ids)
    total_enrollments = enrollments_qs.count()
    total_students = enrollments_qs.values('student_id').distinct().count()

    avg_progress_raw = enrollments_qs.aggregate(avg=Avg('progress_percent'))['avg']
    avg_quiz_raw = QuizAttempt.objects.filter(
        quiz__course_id__in=course_ids,
        submitted_at__isnull=False,
    ).aggregate(avg=Avg('percentage'))['avg']

    avg_performance = Decimal('0.0')
    if avg_quiz_raw is not None:
        avg_performance = Decimal(avg_quiz_raw).quantize(Decimal('0.1'))
    elif avg_progress_raw is not None:
        avg_performance = Decimal(avg_progress_raw).quantize(Decimal('0.1'))

    total_quizzes = Quiz.objects.filter(course_id__in=course_ids).count()
    total_assignments = Assignment.objects.filter(course_id__in=course_ids).count()

    pending_submissions_qs = (
        Submission.objects.filter(
            assignment__course_id__in=course_ids,
            status__in=(Submission.Status.SUBMITTED, Submission.Status.RESUBMIT_REQ),
        )
        .select_related('student', 'assignment', 'assignment__course')
        .order_by('-submitted_at')
    )
    pending_grading_count = pending_submissions_qs.count()
    pending_submissions = list(pending_submissions_qs[:6])

    recent_courses = list(
        owned_qs.select_related('category')
        .annotate(
            enrollment_count=Count('enrollments', distinct=True),
            avg_progress=Avg('enrollments__progress_percent'),
            module_count=Count('modules', distinct=True),
        )
        .order_by('-created_at')[:3]
    )
    _attach_course_visuals_and_metrics(recent_courses)

    # Animated vertical bar chart data (up to 6 real owned courses)
    chart_courses = list(
        owned_qs.annotate(
            enrollment_count=Count('enrollments', distinct=True),
            avg_progress=Avg('enrollments__progress_percent'),
        ).order_by('-enrollment_count', 'course_code')[:6]
    )
    performance_bars = []
    for c in chart_courses:
        pct = float(c.avg_progress or 0)
        performance_bars.append(
            {
                'code': c.course_code,
                'title': c.title,
                'percent': round(pct, 1),
                'enrollments': c.enrollment_count,
            }
        )

    # Real recent activity feed merged from submissions, quiz attempts & enrollments
    activity_items = []
    for sub in (
        Submission.objects.filter(assignment__course_id__in=course_ids)
        .select_related('student', 'assignment', 'assignment__course')
        .order_by('-submitted_at')[:4]
    ):
        activity_items.append(
            {
                'timestamp': sub.submitted_at,
                'icon': 'assignment_turned_in',
                'tone': 'bg-light-primary-container text-primary-deep',
                'actor': sub.student.get_full_name() or sub.student.username,
                'text': f'submitted {sub.assignment.title}',
                'meta': f'{sub.assignment.course.course_code} • Submission',
                'url_name': 'instructor:submission_grade',
                'url_pk': sub.pk,
            }
        )
    for att in (
        QuizAttempt.objects.filter(
            quiz__course_id__in=course_ids, submitted_at__isnull=False
        )
        .select_related('student', 'quiz', 'quiz__course')
        .order_by('-submitted_at')[:4]
    ):
        activity_items.append(
            {
                'timestamp': att.submitted_at,
                'icon': 'quiz',
                'tone': 'bg-light-success-container text-teal-deep',
                'actor': att.student.get_full_name() or att.student.username,
                'text': f'scored {att.percentage}% on {att.quiz.title}',
                'meta': f'{att.quiz.course.course_code} • Quiz Attempt',
                'url_name': 'instructor:quiz_detail',
                'url_pk': att.quiz_id,
            }
        )
    for enr in (
        Enrollment.objects.filter(course_id__in=course_ids)
        .select_related('student', 'course')
        .order_by('-enrolled_at')[:4]
    ):
        activity_items.append(
            {
                'timestamp': enr.enrolled_at,
                'icon': 'person_add',
                'tone': 'bg-light-warning-container text-light-on-warning-container',
                'actor': enr.student.get_full_name() or enr.student.username,
                'text': f'enrolled in {enr.course.title}',
                'meta': f'{enr.course.course_code} • Enrollment',
                'url_name': 'instructor:student_detail',
                'url_pk': enr.pk,
            }
        )
    activity_items.sort(key=lambda item: item['timestamp'], reverse=True)
    recent_activity = activity_items[:5]

    return render(
        request,
        'instructor/dashboard.html',
        {
            'total_courses': total_courses,
            'published_courses': published_courses,
            'draft_courses': draft_courses,
            'total_students': total_students,
            'total_enrollments': total_enrollments,
            'total_quizzes': total_quizzes,
            'total_assignments': total_assignments,
            'pending_grading_count': pending_grading_count,
            'avg_performance': avg_performance,
            'recent_courses': recent_courses,
            'pending_submissions': pending_submissions,
            'performance_bars': performance_bars,
            'recent_activity': recent_activity,
        },
    )


@instructor_required
def course_list(request):
    """Display only courses owned by the logged-in instructor (all for Admin)."""
    qs = (
        _owned_courses_qs(request.user)
        .select_related('category', 'instructor')
        .annotate(
            enrollment_count=Count('enrollments', distinct=True),
            module_count=Count('modules', distinct=True),
            avg_progress=Avg('enrollments__progress_percent'),
        )
        .order_by('-updated_at', 'course_code')
    )

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip().upper()
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(course_code__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )
    if status_filter in {c[0] for c in Course.Status.choices}:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    _attach_course_visuals_and_metrics(list(page_obj.object_list))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'instructor/course_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'status_filter': status_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@instructor_required
def course_create(request):
    """Create a course owned unconditionally by `request.user`."""
    if request.method == 'POST':
        form = InstructorCourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            # Server-side ownership enforcement: never trust client instructor ID
            course.instructor = request.user
            course.full_clean()
            course.save()
            messages.success(
                request,
                f'Course "{course.title}" created successfully.',
            )
            return redirect('instructor:course_detail', pk=course.pk)
    else:
        form = InstructorCourseForm()

    return render(
        request,
        'instructor/course_form.html',
        {'form': form, 'is_edit': False},
    )


@instructor_required
def course_edit(request, pk: int):
    course = get_object_or_404(Course, pk=pk)
    check_can_manage_course_assessments(request.user, course)

    if request.method == 'POST':
        form = InstructorCourseForm(request.POST, instance=course)
        if form.is_valid():
            updated = form.save(commit=False)
            # Preserve existing owner (even when an Admin edits an instructor's course)
            updated.instructor_id = course.instructor_id
            updated.full_clean()
            updated.save()
            messages.success(request, f'Course "{updated.title}" updated.')
            return redirect('instructor:course_detail', pk=updated.pk)
    else:
        form = InstructorCourseForm(instance=course)

    return render(
        request,
        'instructor/course_form.html',
        {'form': form, 'course': course, 'is_edit': True},
    )


@require_POST
@instructor_required
def course_toggle_status(request, pk: int):
    course = get_object_or_404(Course, pk=pk)
    check_can_manage_course_assessments(request.user, course)

    if course.status == Course.Status.PUBLISHED:
        course.status = Course.Status.DRAFT
        label = 'moved to Draft'
    else:
        course.status = Course.Status.PUBLISHED
        label = 'published'
    course.save(update_fields=['status', 'updated_at'])
    messages.success(request, f'"{course.title}" has been {label}.')
    return redirect('instructor:course_detail', pk=course.pk)


@instructor_required
def course_detail(request, pk: int):
    """Instructor course hub: curriculum (modules & lessons), quizzes, assignments & students."""
    course = get_object_or_404(
        Course.objects.select_related('category', 'instructor'), pk=pk
    )
    check_can_manage_course_assessments(request.user, course)

    modules = list(
        course.modules.prefetch_related('lessons').order_by('order_index')
    )
    enrollments = list(
        Enrollment.objects.filter(course=course)
        .select_related('student')
        .order_by('-enrolled_at')[:12]
    )
    quizzes = list(
        Quiz.objects.filter(course=course)
        .annotate(question_count=Count('questions', distinct=True))
        .order_by('title')
    )
    assignments = list(
        Assignment.objects.filter(course=course)
        .annotate(submission_count=Count('submissions', distinct=True))
        .order_by('due_date', 'title')
    )
    avg_progress = (
        Enrollment.objects.filter(course=course).aggregate(
            avg=Avg('progress_percent')
        )['avg']
        or Decimal('0.00')
    )
    total_lessons = sum(len(m.lessons.all()) for m in modules)

    return render(
        request,
        'instructor/course_detail.html',
        {
            'course': course,
            'modules': modules,
            'enrollments': enrollments,
            'enrollment_count': Enrollment.objects.filter(course=course).count(),
            'total_lessons': total_lessons,
            'avg_progress': Decimal(avg_progress).quantize(Decimal('0.1')),
            'quizzes': quizzes,
            'assignments': assignments,
        },
    )


@instructor_required
def module_create(request, course_pk: int):
    course = get_object_or_404(Course, pk=course_pk)
    check_can_manage_course_assessments(request.user, course)

    next_order = (
        course.modules.aggregate(m=Max('order_index'))['m'] or 0
    ) + 1
    if request.method == 'POST':
        form = InstructorModuleForm(request.POST)
        if form.is_valid():
            module = form.save(commit=False)
            module.course = course
            module.full_clean()
            module.save()
            messages.success(request, f'Module "{module.title}" added.')
            return redirect('instructor:course_detail', pk=course.pk)
    else:
        form = InstructorModuleForm(initial={'order_index': next_order})

    return render(
        request,
        'instructor/module_form.html',
        {'form': form, 'course': course, 'is_edit': False},
    )


@instructor_required
def module_edit(request, pk: int):
    module = get_object_or_404(Module.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, module.course)

    if request.method == 'POST':
        form = InstructorModuleForm(request.POST, instance=module)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.course_id = module.course_id
            updated.full_clean()
            updated.save()
            messages.success(request, f'Module "{updated.title}" updated.')
            return redirect('instructor:course_detail', pk=module.course_id)
    else:
        form = InstructorModuleForm(instance=module)

    return render(
        request,
        'instructor/module_form.html',
        {'form': form, 'course': module.course, 'module': module, 'is_edit': True},
    )


@require_POST
@instructor_required
def module_delete(request, pk: int):
    module = get_object_or_404(Module.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, module.course)
    course_pk = module.course_id
    title = module.title
    try:
        module.delete()
        messages.success(request, f'Module "{title}" deleted.')
    except ProtectedError:
        messages.error(
            request,
            f'Cannot delete "{title}" because student progress or assessment records reference it.',
        )
    return redirect('instructor:course_detail', pk=course_pk)


@require_POST
@instructor_required
def module_move(request, pk: int):
    """Swap a module's order_index safely with its adjacent sibling."""
    module = get_object_or_404(Module.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, module.course)
    direction = request.POST.get('direction', '').strip().lower()

    with transaction.atomic():
        if direction == 'up':
            sibling = (
                Module.objects.select_for_update()
                .filter(course=module.course, order_index__lt=module.order_index)
                .order_by('-order_index')
                .first()
            )
        elif direction == 'down':
            sibling = (
                Module.objects.select_for_update()
                .filter(course=module.course, order_index__gt=module.order_index)
                .order_by('order_index')
                .first()
            )
        else:
            sibling = None

        if sibling:
            max_idx = (
                Module.objects.filter(course=module.course).aggregate(
                    m=Max('order_index')
                )['m']
                or 1
            )
            orig_a = module.order_index
            orig_b = sibling.order_index
            module.order_index = max_idx + 100
            module.save(update_fields=['order_index', 'updated_at'])
            sibling.order_index = orig_a
            sibling.save(update_fields=['order_index', 'updated_at'])
            module.order_index = orig_b
            module.save(update_fields=['order_index', 'updated_at'])
            messages.success(request, f'Reordered module "{module.title}".')

    return redirect('instructor:course_detail', pk=module.course_id)


@instructor_required
def lesson_create(request, module_pk: int):
    module = get_object_or_404(Module.objects.select_related('course'), pk=module_pk)
    check_can_manage_course_assessments(request.user, module.course)

    next_order = (
        module.lessons.aggregate(m=Max('order_index'))['m'] or 0
    ) + 1
    if request.method == 'POST':
        form = InstructorLessonForm(request.POST)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.module = module
            lesson.full_clean()
            lesson.save()
            messages.success(request, f'Lesson "{lesson.title}" added.')
            return redirect('instructor:course_detail', pk=module.course_id)
    else:
        form = InstructorLessonForm(initial={'order_index': next_order})

    return render(
        request,
        'instructor/lesson_form.html',
        {'form': form, 'course': module.course, 'module': module, 'is_edit': False},
    )


@instructor_required
def lesson_edit(request, pk: int):
    lesson = get_object_or_404(
        Lesson.objects.select_related('module', 'module__course'), pk=pk
    )
    check_can_manage_course_assessments(request.user, lesson.module.course)

    if request.method == 'POST':
        form = InstructorLessonForm(request.POST, instance=lesson)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.module_id = lesson.module_id
            updated.full_clean()
            updated.save()
            messages.success(request, f'Lesson "{updated.title}" updated.')
            return redirect('instructor:course_detail', pk=lesson.module.course_id)
    else:
        form = InstructorLessonForm(instance=lesson)

    return render(
        request,
        'instructor/lesson_form.html',
        {
            'form': form,
            'course': lesson.module.course,
            'module': lesson.module,
            'lesson': lesson,
            'is_edit': True,
        },
    )


@require_POST
@instructor_required
def lesson_delete(request, pk: int):
    lesson = get_object_or_404(
        Lesson.objects.select_related('module', 'module__course'), pk=pk
    )
    check_can_manage_course_assessments(request.user, lesson.module.course)
    course_pk = lesson.module.course_id
    title = lesson.title
    try:
        lesson.delete()
        messages.success(request, f'Lesson "{title}" deleted.')
    except ProtectedError:
        messages.error(
            request,
            f'Cannot delete "{title}" because student progress records reference it.',
        )
    return redirect('instructor:course_detail', pk=course_pk)


@require_POST
@instructor_required
def lesson_move(request, pk: int):
    """Swap a lesson's order_index safely with its adjacent sibling."""
    lesson = get_object_or_404(
        Lesson.objects.select_related('module', 'module__course'), pk=pk
    )
    check_can_manage_course_assessments(request.user, lesson.module.course)
    direction = request.POST.get('direction', '').strip().lower()

    with transaction.atomic():
        if direction == 'up':
            sibling = (
                Lesson.objects.select_for_update()
                .filter(module=lesson.module, order_index__lt=lesson.order_index)
                .order_by('-order_index')
                .first()
            )
        elif direction == 'down':
            sibling = (
                Lesson.objects.select_for_update()
                .filter(module=lesson.module, order_index__gt=lesson.order_index)
                .order_by('order_index')
                .first()
            )
        else:
            sibling = None

        if sibling:
            max_idx = (
                Lesson.objects.filter(module=lesson.module).aggregate(
                    m=Max('order_index')
                )['m']
                or 1
            )
            orig_a = lesson.order_index
            orig_b = sibling.order_index
            lesson.order_index = max_idx + 100
            lesson.save(update_fields=['order_index', 'updated_at'])
            sibling.order_index = orig_a
            sibling.save(update_fields=['order_index', 'updated_at'])
            lesson.order_index = orig_b
            lesson.save(update_fields=['order_index', 'updated_at'])
            messages.success(request, f'Reordered lesson "{lesson.title}".')

    return redirect('instructor:course_detail', pk=lesson.module.course_id)


@require_POST
@instructor_required
def lesson_toggle_publish(request, pk: int):
    lesson = get_object_or_404(
        Lesson.objects.select_related('module', 'module__course'), pk=pk
    )
    check_can_manage_course_assessments(request.user, lesson.module.course)
    lesson.is_published = not lesson.is_published
    lesson.save(update_fields=['is_published', 'updated_at'])
    state_label = 'published' if lesson.is_published else 'hidden as draft'
    messages.success(request, f'Lesson "{lesson.title}" is now {state_label}.')
    return redirect('instructor:course_detail', pk=lesson.module.course_id)


@instructor_required
def student_list(request):
    """List students enrolled strictly in the logged-in instructor's courses."""
    owned_courses = _owned_courses_qs(request.user).order_by('course_code')
    qs = (
        Enrollment.objects.filter(course__in=owned_courses)
        .select_related('student', 'course')
        .annotate(
            completed_lessons=Count(
                'lesson_progress',
                filter=Q(lesson_progress__is_completed=True),
                distinct=True,
            )
        )
        .order_by('-enrolled_at')
    )

    search_query = request.GET.get('q', '').strip()
    course_filter = request.GET.get('course', '').strip()
    status_filter = request.GET.get('status', '').strip().upper()

    if search_query:
        qs = qs.filter(
            Q(student__first_name__icontains=search_query)
            | Q(student__last_name__icontains=search_query)
            | Q(student__email__icontains=search_query)
            | Q(student__username__icontains=search_query)
            | Q(course__title__icontains=search_query)
        )
    if course_filter.isdigit():
        selected = owned_courses.filter(pk=int(course_filter)).first()
        if selected is None:
            raise PermissionDenied(
                'You do not have permission to view enrollments for that course.'
            )
        qs = qs.filter(course=selected)
    if status_filter in {c[0] for c in Enrollment.Status.choices}:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'instructor/student_list.html',
        {
            'page_obj': page_obj,
            'courses': owned_courses,
            'search_query': search_query,
            'course_filter': course_filter,
            'status_filter': status_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@instructor_required
def student_detail(request, enrollment_pk: int):
    """View a single enrolled student's progress strictly within an owned course."""
    enrollment = get_object_or_404(
        Enrollment.objects.select_related('student', 'course'),
        pk=enrollment_pk,
    )
    check_can_manage_course_assessments(request.user, enrollment.course)

    progress_rows = list(
        LessonProgress.objects.filter(enrollment=enrollment)
        .select_related('lesson', 'lesson__module')
        .order_by('lesson__module__order_index', 'lesson__order_index')
    )
    quiz_attempts = list(
        QuizAttempt.objects.filter(
            student=enrollment.student,
            quiz__course=enrollment.course,
        )
        .select_related('quiz')
        .order_by('-started_at')
    )
    submissions = list(
        Submission.objects.filter(
            student=enrollment.student,
            assignment__course=enrollment.course,
        )
        .select_related('assignment')
        .order_by('-submitted_at')
    )

    return render(
        request,
        'instructor/student_detail.html',
        {
            'enrollment': enrollment,
            'progress_rows': progress_rows,
            'quiz_attempts': quiz_attempts,
            'submissions': submissions,
        },
    )
