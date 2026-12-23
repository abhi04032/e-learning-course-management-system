from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.permissions import student_required
from enrollments.models import Enrollment

from .forms import AssignmentSubmissionForm
from .models import (
    Assignment,
    Question,
    QuestionOption,
    Quiz,
    QuizAttempt,
    QuizResponse,
    Submission,
)
from .services import (
    ensure_enrolled_student,
    finalize_expired_attempt,
    get_attempt_remaining_seconds,
    get_student_safe_quiz_questions,
    is_attempt_expired,
    is_quiz_available,
    record_quiz_response,
    start_quiz_attempt,
    submit_assignment,
    submit_quiz_attempt,
)


def _student_active_course_ids(student) -> list[int]:
    return list(
        Enrollment.objects.filter(
            student=student,
            status__in=(Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED),
        ).values_list('course_id', flat=True)
    )


@student_required
def quiz_list(request):
    """Display published quizzes belonging to the logged-in student's enrolled courses."""
    course_ids = _student_active_course_ids(request.user)
    quizzes_qs = (
        Quiz.objects.filter(course_id__in=course_ids, is_published=True)
        .select_related('course', 'module')
        .annotate(question_count=Count('questions'))
        .order_by('available_until', '-created_at')
    )

    search_query = request.GET.get('q', '').strip()
    state_filter = request.GET.get('state', '').strip().lower()

    if search_query:
        quizzes_qs = quizzes_qs.filter(
            Q(title__icontains=search_query)
            | Q(instructions__icontains=search_query)
            | Q(course__title__icontains=search_query)
            | Q(course__course_code__icontains=search_query)
        )

    now = timezone.now()
    quizzes = list(quizzes_qs)
    quiz_map = {q.pk: q for q in quizzes}
    attempts_by_quiz: dict[int, list[QuizAttempt]] = {}
    for att in QuizAttempt.objects.filter(
        student=request.user,
        quiz_id__in=list(quiz_map.keys()),
    ).select_related('quiz').order_by('-attempt_number'):
        if not att.is_submitted and is_attempt_expired(att, now):
            att = finalize_expired_attempt(att, at_time=now)
        attempts_by_quiz.setdefault(att.quiz_id, []).append(att)

    filtered = []
    for quiz in quizzes:
        q_attempts = attempts_by_quiz.get(quiz.pk, [])
        open_attempt = next((a for a in q_attempts if not a.is_submitted), None)
        submitted_attempts = [a for a in q_attempts if a.is_submitted]
        best_attempt = (
            max(submitted_attempts, key=lambda a: a.percentage)
            if submitted_attempts
            else None
        )
        available = is_quiz_available(quiz, now)

        if open_attempt:
            ui_state = 'in_progress'
            ui_label = 'In Progress'
        elif len(submitted_attempts) >= quiz.max_attempts:
            ui_state = 'completed'
            ui_label = 'Completed'
        elif submitted_attempts:
            ui_state = 'attempted'
            ui_label = 'Attempted'
        elif available:
            ui_state = 'available'
            ui_label = 'Available'
        else:
            ui_state = 'closed'
            ui_label = 'Unavailable'

        quiz.student_attempts = q_attempts
        quiz.attempt_count = len(q_attempts)
        quiz.open_attempt = open_attempt
        quiz.best_attempt = best_attempt
        quiz.is_currently_available = available
        quiz.ui_state = ui_state
        quiz.ui_label = ui_label

        if not state_filter or state_filter == ui_state:
            filtered.append(quiz)

    paginator = Paginator(filtered, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'student/quizzes_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'state_filter': state_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@student_required
def quiz_detail(request, pk: int):
    """Dedicated Quiz Instructions page with eligibility & attempt history."""
    quiz = get_object_or_404(
        Quiz.objects.select_related('course', 'module').filter(is_published=True),
        pk=pk,
    )
    try:
        ensure_enrolled_student(request.user, quiz.course)
    except ValidationError:
        raise PermissionDenied(
            'You must be enrolled in this course to access this quiz.'
        )

    now = timezone.now()
    attempts = []
    for att in QuizAttempt.objects.filter(
        quiz=quiz, student=request.user
    ).select_related('quiz').order_by('-attempt_number'):
        if not att.is_submitted and is_attempt_expired(att, now):
            att = finalize_expired_attempt(att, at_time=now)
        attempts.append(att)
    open_attempt = next((a for a in attempts if not a.is_submitted), None)
    submitted_count = sum(1 for a in attempts if a.is_submitted)
    available = is_quiz_available(quiz, now)
    question_count = quiz.questions.count()
    attempts_remaining = max(0, quiz.max_attempts - len(attempts))
    can_start = bool(
        available and open_attempt is None and attempts_remaining > 0 and question_count > 0
    )

    return render(
        request,
        'student/quiz_detail.html',
        {
            'quiz': quiz,
            'question_count': question_count,
            'attempts': attempts,
            'open_attempt': open_attempt,
            'submitted_count': submitted_count,
            'attempts_remaining': attempts_remaining,
            'is_available': available,
            'can_start': can_start,
        },
    )


@require_POST
@student_required
def quiz_start(request, pk: int):
    """Start a new quiz attempt using `assessments.services.start_quiz_attempt()`."""
    quiz = get_object_or_404(
        Quiz.objects.select_related('course').filter(is_published=True), pk=pk
    )
    try:
        ensure_enrolled_student(request.user, quiz.course)
    except ValidationError:
        raise PermissionDenied(
            'You must be enrolled in this course to start this quiz.'
        )

    if quiz.questions.count() == 0:
        messages.warning(request, 'This quiz does not have any questions yet.')
        return redirect('assessments:quiz_detail', pk=quiz.pk)

    try:
        attempt = start_quiz_attempt(quiz, request.user)
    except ValidationError as exc:
        existing_open = QuizAttempt.objects.filter(
            quiz=quiz,
            student=request.user,
            submitted_at__isnull=True,
        ).first()
        if existing_open:
            messages.info(request, 'Resuming your in-progress quiz attempt.')
            return redirect('assessments:quiz_take', attempt_id=existing_open.pk)
        messages.error(request, exc.messages[0])
        return redirect('assessments:quiz_detail', pk=quiz.pk)

    messages.info(
        request,
        f'Attempt #{attempt.attempt_number} started. Good luck!',
    )
    return redirect('assessments:quiz_take', attempt_id=attempt.pk)


@student_required
def quiz_take(request, attempt_id: int):
    """
    Interactive single-choice MCQ quiz runner.
    Uses `get_student_safe_quiz_questions()` so `is_correct` is NEVER exposed.
    """
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related('quiz', 'quiz__course'),
        pk=attempt_id,
    )
    if attempt.student_id != request.user.pk:
        raise PermissionDenied('You cannot access another student\'s quiz attempt.')
    if attempt.is_submitted:
        return redirect('assessments:quiz_result', attempt_id=attempt.pk)

    now = timezone.now()
    if is_attempt_expired(attempt, now):
        finalize_expired_attempt(attempt, at_time=now)
        messages.warning(
            request,
            'Your quiz time limit has expired. This attempt has been finalized automatically.',
        )
        return redirect('assessments:quiz_result', attempt_id=attempt.pk)

    questions = get_student_safe_quiz_questions(attempt.quiz)
    existing_selected = {
        r.question_id: r.selected_option_id
        for r in QuizResponse.objects.filter(attempt=attempt)
    }
    for q in questions:
        q['selected_option_id'] = existing_selected.get(q['id'])

    remaining_seconds = get_attempt_remaining_seconds(attempt, now)
    time_expired = False

    return render(
        request,
        'student/quiz_take.html',
        {
            'attempt': attempt,
            'quiz': attempt.quiz,
            'questions': questions,
            'remaining_seconds': remaining_seconds,
            'time_expired': time_expired,
        },
    )


@require_POST
@student_required
def quiz_submit(request, attempt_id: int):
    """
    Record all submitted MCQ answers via `record_quiz_response()` and grade
    atomically via `submit_quiz_attempt()`. Strictly enforces the server-side
    deadline using a single request-arrival timestamp; never trusts client-side
    timers, timestamps, or scores.
    """
    now = timezone.now()
    quiz_questions = []
    options_map = {}

    try:
        with transaction.atomic():
            attempt = (
                QuizAttempt.objects.select_for_update()
                .select_related('quiz', 'quiz__course')
                .filter(pk=attempt_id)
                .first()
            )
            if attempt is None:
                raise Http404('Quiz attempt not found.')
            if attempt.student_id != request.user.pk:
                raise PermissionDenied(
                    'You cannot submit another student\'s quiz attempt.'
                )
            if attempt.is_submitted:
                messages.info(request, 'This attempt was already submitted.')
                return redirect('assessments:quiz_result', attempt_id=attempt.pk)

            if is_attempt_expired(attempt, now):
                # Reject all newly POSTed late answers and safely finalize using
                # only responses recorded on the server before expiration.
                finalize_expired_attempt(attempt, at_time=now)
                messages.warning(
                    request,
                    'The time limit for this attempt expired before your submission '
                    'was received. Late answers were not accepted, and your attempt '
                    'has been finalized automatically.',
                )
                return redirect('assessments:quiz_result', attempt_id=attempt.pk)

            quiz_questions = list(
                Question.objects.filter(quiz=attempt.quiz).order_by('order_index')
            )
            options_map = {
                opt.pk: opt
                for opt in QuestionOption.objects.filter(question__quiz=attempt.quiz)
            }

            for question in quiz_questions:
                raw_opt_id = request.POST.get(f'question_{question.pk}', '').strip()
                selected_option = None
                if raw_opt_id.isdigit():
                    candidate = options_map.get(int(raw_opt_id))
                    if candidate is not None and candidate.question_id == question.pk:
                        selected_option = candidate
                # Skip if already recorded on this attempt
                if not QuizResponse.objects.filter(
                    attempt=attempt, question=question
                ).exists():
                    record_quiz_response(
                        attempt,
                        request.user,
                        question,
                        selected_option,
                        at_time=now,
                    )
            graded = submit_quiz_attempt(attempt, request.user, at_time=now)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect('assessments:quiz_detail', pk=attempt.quiz_id)

    if graded.passed:
        messages.success(
            request,
            f'Quiz submitted! You scored {graded.percentage}% (Passed).',
        )
    else:
        messages.info(
            request,
            f'Quiz submitted! You scored {graded.percentage}%. Review your answers below.',
        )
    return redirect('assessments:quiz_result', attempt_id=graded.pk)


@student_required
def quiz_result(request, attempt_id: int):
    """
    Quiz Results & post-submission Answer Review.
    Strictly restricted to the owning student AND only after submission.
    """
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related('quiz', 'quiz__course'),
        pk=attempt_id,
    )
    if attempt.student_id != request.user.pk:
        raise PermissionDenied('You cannot view another student\'s quiz results.')
    if not attempt.is_submitted:
        messages.warning(request, 'Submit your attempt first to view results.')
        return redirect('assessments:quiz_take', attempt_id=attempt.pk)

    responses_by_q = {
        r.question_id: r
        for r in QuizResponse.objects.filter(attempt=attempt).select_related(
            'selected_option'
        )
    }
    questions = list(
        Question.objects.filter(quiz=attempt.quiz)
        .prefetch_related('options')
        .order_by('order_index')
    )

    review_items = []
    correct_count = 0
    for q in questions:
        resp = responses_by_q.get(q.pk)
        correct_opt = next((o for o in q.options.all() if o.is_correct), None)
        is_correct = bool(resp and resp.is_correct)
        if is_correct:
            correct_count += 1
        review_items.append(
            {
                'question': q,
                'response': resp,
                'selected_option': resp.selected_option if resp else None,
                'correct_option': correct_opt,
                'is_correct': is_correct,
                'points_awarded': resp.points_awarded if resp else 0,
            }
        )

    return render(
        request,
        'student/quiz_result.html',
        {
            'attempt': attempt,
            'quiz': attempt.quiz,
            'review_items': review_items,
            'total_questions': len(questions),
            'correct_count': correct_count,
        },
    )


@student_required
def assignment_list(request):
    """Display published assignments in the logged-in student's enrolled courses."""
    course_ids = _student_active_course_ids(request.user)
    asg_qs = (
        Assignment.objects.filter(course_id__in=course_ids, is_published=True)
        .select_related('course', 'module')
        .order_by('due_date', '-created_at')
    )

    search_query = request.GET.get('q', '').strip()
    state_filter = request.GET.get('state', '').strip().lower()

    if search_query:
        asg_qs = asg_qs.filter(
            Q(title__icontains=search_query)
            | Q(instructions__icontains=search_query)
            | Q(course__title__icontains=search_query)
            | Q(course__course_code__icontains=search_query)
        )

    assignments = list(asg_qs)
    sub_map = {
        s.assignment_id: s
        for s in Submission.objects.filter(
            student=request.user,
            assignment_id__in=[a.pk for a in assignments],
        )
    }

    now = timezone.now()
    filtered = []
    for asg in assignments:
        sub = sub_map.get(asg.pk)
        if sub:
            if sub.status == Submission.Status.GRADED:
                ui_state = 'graded'
                ui_label = 'Graded'
            elif sub.status == Submission.Status.RESUBMIT_REQ:
                ui_state = 'resubmit'
                ui_label = 'Resubmission Requested'
            else:
                ui_state = 'submitted'
                ui_label = 'Submitted'
        elif asg.due_date and now > asg.due_date:
            ui_state = 'overdue'
            ui_label = 'Overdue'
        else:
            ui_state = 'pending'
            ui_label = 'Pending'

        asg.student_submission = sub
        asg.ui_state = ui_state
        asg.ui_label = ui_label

        if not state_filter or state_filter == ui_state:
            filtered.append(asg)

    paginator = Paginator(filtered, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'student/assignments_list.html',
        {
            'page_obj': page_obj,
            'search_query': search_query,
            'state_filter': state_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@student_required
def assignment_detail(request, pk: int):
    """Display assignment instructions, submission form, status, grade & feedback."""
    assignment = get_object_or_404(
        Assignment.objects.select_related('course', 'module').filter(
            is_published=True
        ),
        pk=pk,
    )
    try:
        ensure_enrolled_student(request.user, assignment.course)
    except ValidationError:
        raise PermissionDenied(
            'You must be enrolled in this course to access this assignment.'
        )

    submission = (
        Submission.objects.filter(assignment=assignment, student=request.user)
        .select_related('graded_by')
        .first()
    )
    is_overdue = bool(
        not submission and assignment.due_date and timezone.now() > assignment.due_date
    )
    form = AssignmentSubmissionForm() if submission is None else None

    return render(
        request,
        'student/assignment_detail.html',
        {
            'assignment': assignment,
            'submission': submission,
            'is_overdue': is_overdue,
            'form': form,
        },
    )


@require_POST
@student_required
def assignment_submit(request, pk: int):
    """Submit a student assignment via `assessments.services.submit_assignment()`."""
    assignment = get_object_or_404(
        Assignment.objects.select_related('course').filter(is_published=True),
        pk=pk,
    )
    try:
        ensure_enrolled_student(request.user, assignment.course)
    except ValidationError:
        raise PermissionDenied(
            'You must be enrolled in this course to submit this assignment.'
        )

    existing = Submission.objects.filter(
        assignment=assignment, student=request.user
    ).first()
    if existing:
        messages.info(request, 'You have already submitted this assignment.')
        return redirect('assessments:assignment_detail', pk=assignment.pk)

    form = AssignmentSubmissionForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            'student/assignment_detail.html',
            {
                'assignment': assignment,
                'submission': None,
                'is_overdue': bool(
                    assignment.due_date and timezone.now() > assignment.due_date
                ),
                'form': form,
            },
            status=200,
        )

    try:
        sub = submit_assignment(
            assignment,
            request.user,
            submission_text=form.cleaned_data['submission_text'],
            file_path=form.cleaned_data['file_path'],
        )
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect('assessments:assignment_detail', pk=assignment.pk)

    if sub.is_late:
        messages.warning(
            request,
            'Assignment submitted after the due date (marked as Late).',
        )
    else:
        messages.success(request, 'Assignment submitted successfully!')
    return redirect('assessments:assignment_detail', pk=assignment.pk)
