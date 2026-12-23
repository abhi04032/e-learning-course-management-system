from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg, Count, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User
from assessments.models import Assignment, Quiz, QuizAttempt, Submission
from courses.models import Category, Course
from enrollments.models import Enrollment, LessonProgress

from .admin_forms import AdminCategoryForm, AdminUserUpdateForm
from .permissions import admin_required


@admin_required
def dashboard(request):
    """Platform-wide Lumina Admin Console backed strictly by live DB aggregates."""
    user_counts = User.objects.aggregate(
        total=Count('pk'),
        students=Count('pk', filter=Q(role=User.Role.STUDENT)),
        instructors=Count('pk', filter=Q(role=User.Role.INSTRUCTOR)),
        admins=Count('pk', filter=Q(role=User.Role.ADMIN)),
        active=Count('pk', filter=Q(is_active=True)),
    )
    course_counts = Course.objects.aggregate(
        total=Count('pk'),
        published=Count('pk', filter=Q(status=Course.Status.PUBLISHED)),
        draft=Count('pk', filter=Q(status=Course.Status.DRAFT)),
        archived=Count('pk', filter=Q(status=Course.Status.ARCHIVED)),
    )
    total_categories = Category.objects.count()
    enrollment_counts = Enrollment.objects.aggregate(
        total=Count('pk'),
        completed=Count('pk', filter=Q(status=Enrollment.Status.COMPLETED)),
        avg_progress=Avg('progress_percent'),
    )
    total_quizzes = Quiz.objects.count()
    total_attempts = QuizAttempt.objects.filter(submitted_at__isnull=False).count()
    avg_quiz_raw = QuizAttempt.objects.filter(
        submitted_at__isnull=False
    ).aggregate(avg=Avg('percentage'))['avg']
    avg_quiz_score = (
        Decimal(avg_quiz_raw).quantize(Decimal('0.1'))
        if avg_quiz_raw is not None
        else Decimal('0.0')
    )
    total_assignments = Assignment.objects.count()
    submission_counts = Submission.objects.aggregate(
        total=Count('pk'),
        pending=Count(
            'pk',
            filter=Q(
                status__in=(
                    Submission.Status.SUBMITTED,
                    Submission.Status.RESUBMIT_REQ,
                )
            ),
        ),
        graded=Count('pk', filter=Q(status=Submission.Status.GRADED)),
    )

    # Bar chart: role distribution %
    total_u = max(user_counts['total'] or 0, 1)
    role_bars = [
        {
            'label': 'Students',
            'count': user_counts['students'] or 0,
            'pct': round((user_counts['students'] or 0) * 100 / total_u, 1),
        },
        {
            'label': 'Instructors',
            'count': user_counts['instructors'] or 0,
            'pct': round((user_counts['instructors'] or 0) * 100 / total_u, 1),
        },
        {
            'label': 'Admins',
            'count': user_counts['admins'] or 0,
            'pct': round((user_counts['admins'] or 0) * 100 / total_u, 1),
        },
    ]

    # Top courses by enrollment (up to 6 real rows)
    top_courses = list(
        Course.objects.select_related('category', 'instructor')
        .annotate(enrollment_count=Count('enrollments', distinct=True))
        .order_by('-enrollment_count', 'course_code')[:6]
    )
    max_enr = max([c.enrollment_count for c in top_courses] or [1]) or 1
    course_bars = [
        {
            'code': c.course_code,
            'title': c.title,
            'count': c.enrollment_count,
            'pct': round(c.enrollment_count * 100 / max_enr, 1) if c.enrollment_count else 0,
        }
        for c in top_courses
    ]

    # Real recent platform activity merged from existing records (no new table)
    activity = []
    for u in User.objects.order_by('-date_joined')[:4]:
        activity.append(
            {
                'timestamp': u.date_joined,
                'icon': 'person_add',
                'tone': 'bg-light-primary-container text-primary-deep',
                'actor': u.get_full_name() or u.username,
                'text': f'registered as {u.get_role_display()}',
                'meta': u.email,
            }
        )
    for enr in (
        Enrollment.objects.select_related('student', 'course')
        .order_by('-enrolled_at')[:4]
    ):
        activity.append(
            {
                'timestamp': enr.enrolled_at,
                'icon': 'school',
                'tone': 'bg-light-success-container text-teal-deep',
                'actor': enr.student.get_full_name() or enr.student.username,
                'text': f'enrolled in {enr.course.title}',
                'meta': enr.course.course_code,
            }
        )
    for sub in (
        Submission.objects.select_related('student', 'assignment', 'assignment__course')
        .order_by('-submitted_at')[:4]
    ):
        activity.append(
            {
                'timestamp': sub.submitted_at,
                'icon': 'assignment_turned_in',
                'tone': 'bg-light-warning-container text-light-on-warning-container',
                'actor': sub.student.get_full_name() or sub.student.username,
                'text': f'submitted {sub.assignment.title}',
                'meta': sub.assignment.course.course_code,
            }
        )
    activity.sort(key=lambda item: item['timestamp'], reverse=True)
    recent_activity = activity[:6]

    recent_users = list(User.objects.order_by('-date_joined')[:5])

    return render(
        request,
        'admin_portal/dashboard.html',
        {
            'user_counts': user_counts,
            'course_counts': course_counts,
            'total_categories': total_categories,
            'enrollment_counts': enrollment_counts,
            'avg_progress': Decimal(enrollment_counts['avg_progress'] or 0).quantize(Decimal('0.1')),
            'total_quizzes': total_quizzes,
            'total_attempts': total_attempts,
            'avg_quiz_score': avg_quiz_score,
            'total_assignments': total_assignments,
            'submission_counts': submission_counts,
            'role_bars': role_bars,
            'course_bars': course_bars,
            'recent_activity': recent_activity,
            'recent_users': recent_users,
        },
    )


@admin_required
def user_list(request):
    qs = User.objects.annotate(
        enrollment_count=Count('enrollments', distinct=True),
        taught_count=Count('courses_taught', distinct=True),
    ).order_by('-date_joined')

    search_query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip().upper()
    status_filter = request.GET.get('status', '').strip().lower()

    if search_query:
        qs = qs.filter(
            Q(username__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
        )
    if role_filter in {c[0] for c in User.Role.choices}:
        qs = qs.filter(role=role_filter)
    if status_filter == 'active':
        qs = qs.filter(is_active=True)
    elif status_filter == 'inactive':
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/user_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'role_filter': role_filter,
            'status_filter': status_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@admin_required
def user_detail(request, pk: int):
    target = get_object_or_404(User.objects.select_related('profile'), pk=pk)
    enrollments = list(
        Enrollment.objects.filter(student=target)
        .select_related('course')
        .order_by('-enrolled_at')[:10]
    )
    taught_courses = list(
        Course.objects.filter(instructor=target)
        .select_related('category')
        .annotate(enrollment_count=Count('enrollments', distinct=True))
        .order_by('-created_at')[:10]
    )
    attempts = list(
        QuizAttempt.objects.filter(student=target)
        .select_related('quiz', 'quiz__course')
        .order_by('-started_at')[:8]
    )
    submissions = list(
        Submission.objects.filter(student=target)
        .select_related('assignment', 'assignment__course')
        .order_by('-submitted_at')[:8]
    )
    return render(
        request,
        'admin_portal/user_detail.html',
        {
            'target': target,
            'enrollments': enrollments,
            'taught_courses': taught_courses,
            'attempts': attempts,
            'submissions': submissions,
        },
    )


@admin_required
def user_edit(request, pk: int):
    target = get_object_or_404(User, pk=pk)
    # Prevent non-superuser admins from modifying superuser accounts
    if target.is_superuser and not request.user.is_superuser:
        raise PermissionDenied('Only a superuser can modify a superuser account.')

    if request.method == 'POST':
        form = AdminUserUpdateForm(request.POST, instance=target, actor=request.user)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Updated account settings for {target.get_full_name() or target.username}.',
            )
            return redirect('admin_portal:user_detail', pk=target.pk)
    else:
        form = AdminUserUpdateForm(instance=target, actor=request.user)

    return render(
        request,
        'admin_portal/user_form.html',
        {'form': form, 'target': target},
    )


@require_POST
@admin_required
def user_toggle_active(request, pk: int):
    target = get_object_or_404(User, pk=pk)
    if target.is_superuser and not request.user.is_superuser:
        raise PermissionDenied('Only a superuser can modify a superuser account.')
    if target.pk == request.user.pk:
        messages.error(request, 'You cannot deactivate your own admin account.')
        return redirect('admin_portal:user_detail', pk=target.pk)

    if target.is_active and target.role == User.Role.ADMIN:
        other_active_admins = User.objects.filter(
            role=User.Role.ADMIN, is_active=True
        ).exclude(pk=target.pk).count()
        if other_active_admins == 0:
            messages.error(
                request, 'Cannot deactivate the last active ADMIN account.'
            )
            return redirect('admin_portal:user_detail', pk=target.pk)

    target.is_active = not target.is_active
    target.save(update_fields=['is_active'])
    label = 'activated' if target.is_active else 'deactivated'
    messages.success(
        request,
        f'Account {target.get_full_name() or target.username} {label}.',
    )
    return redirect('admin_portal:user_detail', pk=target.pk)


@admin_required
def category_list(request):
    qs = Category.objects.annotate(
        course_count=Count('courses', distinct=True)
    ).order_by('name')
    search_query = request.GET.get('q', '').strip()
    if search_query:
        qs = qs.filter(Q(name__icontains=search_query) | Q(slug__icontains=search_query))

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/category_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@admin_required
def category_create(request):
    if request.method == 'POST':
        form = AdminCategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f'Category "{cat.name}" created.')
            return redirect('admin_portal:category_list')
    else:
        form = AdminCategoryForm()
    return render(
        request,
        'admin_portal/category_form.html',
        {'form': form, 'is_edit': False},
    )


@admin_required
def category_edit(request, pk: int):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = AdminCategoryForm(request.POST, instance=cat)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f'Category "{cat.name}" updated.')
            return redirect('admin_portal:category_list')
    else:
        form = AdminCategoryForm(instance=cat)
    return render(
        request,
        'admin_portal/category_form.html',
        {'form': form, 'category': cat, 'is_edit': True},
    )


@require_POST
@admin_required
def category_delete(request, pk: int):
    cat = get_object_or_404(Category, pk=pk)
    if cat.courses.exists():
        messages.error(
            request,
            f'Cannot delete "{cat.name}" because {cat.courses.count()} course(s) are assigned to it.',
        )
        return redirect('admin_portal:category_list')
    try:
        name = cat.name
        cat.delete()
        messages.success(request, f'Category "{name}" deleted.')
    except ProtectedError:
        messages.error(
            request,
            f'Cannot delete "{cat.name}" because existing courses reference it.',
        )
    return redirect('admin_portal:category_list')


@admin_required
def course_list(request):
    qs = (
        Course.objects.select_related('category', 'instructor')
        .annotate(
            enrollment_count=Count('enrollments', distinct=True),
            module_count=Count('modules', distinct=True),
            avg_progress=Avg('enrollments__progress_percent'),
        )
        .order_by('-updated_at', 'course_code')
    )
    categories = Category.objects.order_by('name')
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip().upper()
    cat_filter = request.GET.get('category', '').strip()

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(course_code__icontains=search_query)
            | Q(instructor__username__icontains=search_query)
            | Q(instructor__email__icontains=search_query)
        )
    if status_filter in {c[0] for c in Course.Status.choices}:
        qs = qs.filter(status=status_filter)
    if cat_filter.isdigit():
        qs = qs.filter(category_id=int(cat_filter))

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/course_list.html',
        {
            'page_obj': page_obj,
            'categories': categories,
            'search_query': search_query,
            'status_filter': status_filter,
            'cat_filter': cat_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@admin_required
def course_detail(request, pk: int):
    course = get_object_or_404(
        Course.objects.select_related('category', 'instructor'), pk=pk
    )
    modules = list(course.modules.prefetch_related('lessons').order_by('order_index'))
    enrollments = list(
        Enrollment.objects.filter(course=course)
        .select_related('student')
        .order_by('-enrolled_at')[:15]
    )
    quizzes = list(
        Quiz.objects.filter(course=course)
        .annotate(question_count=Count('questions', distinct=True))
    )
    assignments = list(
        Assignment.objects.filter(course=course)
        .annotate(submission_count=Count('submissions', distinct=True))
    )
    return render(
        request,
        'admin_portal/course_detail.html',
        {
            'course': course,
            'modules': modules,
            'enrollments': enrollments,
            'enrollment_count': Enrollment.objects.filter(course=course).count(),
            'quizzes': quizzes,
            'assignments': assignments,
        },
    )


@require_POST
@admin_required
def course_toggle_status(request, pk: int):
    course = get_object_or_404(Course, pk=pk)
    if course.status == Course.Status.PUBLISHED:
        course.status = Course.Status.DRAFT
        label = 'moved to Draft'
    else:
        course.status = Course.Status.PUBLISHED
        label = 'published'
    course.save(update_fields=['status', 'updated_at'])
    messages.success(request, f'Course "{course.title}" {label}.')
    return redirect('admin_portal:course_detail', pk=course.pk)


@admin_required
def enrollment_list(request):
    qs = (
        Enrollment.objects.select_related('student', 'course', 'course__instructor')
        .order_by('-enrolled_at')
    )
    courses = Course.objects.order_by('course_code')
    search_query = request.GET.get('q', '').strip()
    course_filter = request.GET.get('course', '').strip()
    status_filter = request.GET.get('status', '').strip().upper()

    if search_query:
        qs = qs.filter(
            Q(student__username__icontains=search_query)
            | Q(student__email__icontains=search_query)
            | Q(student__first_name__icontains=search_query)
            | Q(student__last_name__icontains=search_query)
            | Q(course__title__icontains=search_query)
            | Q(course__course_code__icontains=search_query)
        )
    if course_filter.isdigit():
        qs = qs.filter(course_id=int(course_filter))
    if status_filter in {c[0] for c in Enrollment.Status.choices}:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/enrollment_list.html',
        {
            'page_obj': page_obj,
            'courses': courses,
            'search_query': search_query,
            'course_filter': course_filter,
            'status_filter': status_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@admin_required
def enrollment_detail(request, pk: int):
    enrollment = get_object_or_404(
        Enrollment.objects.select_related('student', 'course', 'course__instructor'),
        pk=pk,
    )
    progress_rows = list(
        LessonProgress.objects.filter(enrollment=enrollment)
        .select_related('lesson', 'lesson__module')
        .order_by('lesson__module__order_index', 'lesson__order_index')
    )
    attempts = list(
        QuizAttempt.objects.filter(
            student=enrollment.student, quiz__course=enrollment.course
        )
        .select_related('quiz')
        .order_by('-started_at')
    )
    submissions = list(
        Submission.objects.filter(
            student=enrollment.student, assignment__course=enrollment.course
        )
        .select_related('assignment')
        .order_by('-submitted_at')
    )
    return render(
        request,
        'admin_portal/enrollment_detail.html',
        {
            'enrollment': enrollment,
            'progress_rows': progress_rows,
            'attempts': attempts,
            'submissions': submissions,
        },
    )


@admin_required
def quiz_list(request):
    qs = (
        Quiz.objects.select_related('course', 'course__instructor')
        .annotate(
            question_count=Count('questions', distinct=True),
            attempt_count=Count('attempts', distinct=True),
        )
        .order_by('-created_at')
    )
    search_query = request.GET.get('q', '').strip()
    if search_query:
        qs = qs.filter(Q(title__icontains=search_query) | Q(course__title__icontains=search_query))

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/quiz_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@admin_required
def quiz_detail(request, pk: int):
    quiz = get_object_or_404(
        Quiz.objects.select_related('course', 'course__instructor'), pk=pk
    )
    questions = list(quiz.questions.prefetch_related('options').order_by('order_index'))
    attempts = list(
        QuizAttempt.objects.filter(quiz=quiz)
        .select_related('student')
        .order_by('-started_at')[:20]
    )
    submitted_qs = QuizAttempt.objects.filter(quiz=quiz, submitted_at__isnull=False)
    avg_score = submitted_qs.aggregate(avg=Avg('percentage'))['avg']
    pass_count = submitted_qs.filter(passed=True).count()
    submitted_total = submitted_qs.count()
    pass_rate = round(pass_count * 100 / submitted_total, 1) if submitted_total else 0.0

    return render(
        request,
        'admin_portal/quiz_detail.html',
        {
            'quiz': quiz,
            'questions': questions,
            'attempts': attempts,
            'avg_score': Decimal(avg_score or 0).quantize(Decimal('0.1')),
            'submitted_total': submitted_total,
            'pass_rate': pass_rate,
        },
    )


@admin_required
def assignment_list(request):
    qs = (
        Assignment.objects.select_related('course', 'course__instructor')
        .annotate(
            submission_count=Count('submissions', distinct=True),
            pending_count=Count(
                'submissions',
                filter=Q(
                    submissions__status__in=(
                        Submission.Status.SUBMITTED,
                        Submission.Status.RESUBMIT_REQ,
                    )
                ),
                distinct=True,
            ),
            graded_count=Count(
                'submissions',
                filter=Q(submissions__status=Submission.Status.GRADED),
                distinct=True,
            ),
        )
        .order_by('-created_at')
    )
    search_query = request.GET.get('q', '').strip()
    if search_query:
        qs = qs.filter(Q(title__icontains=search_query) | Q(course__title__icontains=search_query))

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/assignment_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@admin_required
def submission_list(request):
    qs = (
        Submission.objects.select_related(
            'student', 'assignment', 'assignment__course', 'graded_by'
        )
        .order_by('-submitted_at')
    )
    status_filter = request.GET.get('status', '').strip().upper()
    search_query = request.GET.get('q', '').strip()

    if status_filter in {c[0] for c in Submission.Status.choices}:
        qs = qs.filter(status=status_filter)
    if search_query:
        qs = qs.filter(
            Q(student__username__icontains=search_query)
            | Q(student__email__icontains=search_query)
            | Q(assignment__title__icontains=search_query)
            | Q(assignment__course__course_code__icontains=search_query)
        )

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'admin_portal/submission_list.html',
        {
            'page_obj': page_obj,
            'status_filter': status_filter,
            'search_query': search_query,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )
