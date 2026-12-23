from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import math

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from accounts.models import User
from enrollments.models import Enrollment

from .models import (
    Assignment,
    Question,
    QuestionOption,
    Quiz,
    QuizAttempt,
    QuizResponse,
    Submission,
)

ZERO_SCORE = Decimal('0.00')
HUNDRED = Decimal('100.00')


def check_can_manage_course_assessments(user: User, course) -> None:
    """Allow only ADMIN users or the instructor who owns the course."""
    if not user.is_authenticated:
        raise PermissionDenied('Authentication required.')
    if user.role == User.Role.ADMIN:
        return
    if user.role == User.Role.INSTRUCTOR and course.instructor_id == user.pk:
        return
    raise PermissionDenied(
        'Only an Admin or the course Instructor can manage or grade this assessment.'
    )


def ensure_enrolled_student(student: User, course) -> Enrollment:
    """Verify user is a STUDENT actively enrolled (or completed) in `course`."""
    if not student.is_authenticated or student.role != User.Role.STUDENT:
        raise ValidationError(
            'Only users with the STUDENT role can take assessments.'
        )
    enrollment = Enrollment.objects.filter(
        student=student,
        course=course,
        status__in=(Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED),
    ).first()
    if enrollment is None:
        raise ValidationError(
            'Student must be actively enrolled in this course.'
        )
    return enrollment


def is_quiz_available(quiz: Quiz, at_time=None) -> bool:
    """Return True when quiz is published and inside its availability window."""
    if not quiz.is_published:
        return False
    now = at_time or timezone.now()
    if quiz.available_from and now < quiz.available_from:
        return False
    if quiz.available_until and now > quiz.available_until:
        return False
    return True


def get_student_safe_quiz_questions(quiz: Quiz) -> list[dict]:
    """
    Return quiz questions and options WITHOUT exposing `is_correct` flags.
    Safe for rendering quiz attempts to students before submission.
    """
    questions_data = []
    questions = quiz.questions.prefetch_related('options').order_by('order_index')
    for q in questions:
        options_data = [
            {
                'id': opt.pk,
                'option_text': opt.option_text,
                'order_index': opt.order_index,
            }
            for opt in q.options.all()
        ]
        questions_data.append(
            {
                'id': q.pk,
                'question_text': q.question_text,
                'points': q.points,
                'order_index': q.order_index,
                'options': options_data,
            }
        )
    return questions_data


def get_attempt_deadline(attempt: QuizAttempt) -> datetime | None:
    """
    Compute the authoritative server-side deadline for a quiz attempt using
    only persisted database fields (`started_at`, `quiz.time_limit_minutes`,
    and `quiz.available_until`). Never relies on client-supplied values.

    When both a time limit and closing window exist, the earlier timestamp wins.
    """
    deadlines: list[datetime] = []
    quiz = attempt.quiz
    if quiz.time_limit_minutes is not None and quiz.time_limit_minutes > 0:
        deadlines.append(
            attempt.started_at + timedelta(minutes=quiz.time_limit_minutes)
        )
    if quiz.available_until is not None:
        deadlines.append(quiz.available_until)
    return min(deadlines) if deadlines else None


def is_attempt_expired(
    attempt: QuizAttempt,
    at_time: datetime | None = None,
) -> bool:
    """
    Return True strictly after the server-calculated deadline (`now > deadline`).
    Submissions received exactly at the deadline (`now == deadline`) remain valid.
    """
    if attempt.submitted_at is not None:
        return False
    deadline = get_attempt_deadline(attempt)
    if deadline is None:
        return False
    now = at_time or timezone.now()
    return now > deadline


def get_attempt_remaining_seconds(
    attempt: QuizAttempt,
    at_time: datetime | None = None,
) -> int | None:
    """
    Return whole remaining seconds (ceiling-rounded so 0 appears only once the
    deadline has been reached) for rendering the read-only UI countdown, or None
    when the attempt has no deadline.
    """
    deadline = get_attempt_deadline(attempt)
    if deadline is None:
        return None
    now = at_time or timezone.now()
    delta = (deadline - now).total_seconds()
    if delta <= 0:
        return 0
    return math.ceil(delta)


def _grade_and_close_attempt(
    locked_attempt: QuizAttempt,
    submitted_at: datetime,
) -> QuizAttempt:
    """
    Shared atomic grading core. Caller must already hold `select_for_update()`
    on `locked_attempt` and verify `locked_attempt.submitted_at is None`.
    """
    max_score_agg = locked_attempt.quiz.questions.aggregate(
        total=Sum('points')
    )['total']
    max_score = Decimal(max_score_agg or ZERO_SCORE).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )

    score_obtained = ZERO_SCORE
    responses = (
        QuizResponse.objects.select_for_update()
        .select_related('question', 'selected_option')
        .filter(attempt=locked_attempt)
    )
    for resp in responses:
        if (
            resp.selected_option is not None
            and resp.selected_option.question_id == resp.question_id
            and resp.selected_option.is_correct
        ):
            resp.is_correct = True
            resp.points_awarded = resp.question.points
            score_obtained += resp.question.points
        else:
            resp.is_correct = False
            resp.points_awarded = ZERO_SCORE
        resp.save(update_fields=['is_correct', 'points_awarded'])

    score_obtained = score_obtained.quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    if max_score == ZERO_SCORE:
        percentage = ZERO_SCORE
    else:
        percentage = (score_obtained * HUNDRED / max_score).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

    locked_attempt.score_obtained = score_obtained
    locked_attempt.max_score = max_score
    locked_attempt.percentage = percentage
    locked_attempt.passed = percentage >= locked_attempt.quiz.pass_percent
    locked_attempt.submitted_at = submitted_at
    locked_attempt.save(
        update_fields=[
            'score_obtained',
            'max_score',
            'percentage',
            'passed',
            'submitted_at',
        ]
    )
    return locked_attempt


def _sync_attempt_fields(target: QuizAttempt, source: QuizAttempt) -> None:
    target.score_obtained = source.score_obtained
    target.max_score = source.max_score
    target.percentage = source.percentage
    target.passed = source.passed
    target.submitted_at = source.submitted_at


def finalize_expired_attempt(
    attempt: QuizAttempt,
    at_time: datetime | None = None,
) -> QuizAttempt:
    """
    Safely finalize and auto-grade an expired in-progress attempt using ONLY
    responses already persisted on the server before expiration.

    Idempotent if the attempt has already been submitted. Raises ValidationError
    if the attempt has NOT yet expired.
    """
    now = at_time or timezone.now()
    with transaction.atomic():
        locked_attempt = QuizAttempt.objects.select_for_update().select_related(
            'quiz'
        ).get(pk=attempt.pk)
        if locked_attempt.submitted_at is not None:
            _sync_attempt_fields(attempt, locked_attempt)
            return locked_attempt
        if not is_attempt_expired(locked_attempt, now):
            raise ValidationError('This quiz attempt has not expired yet.')
        _grade_and_close_attempt(locked_attempt, now)
        _sync_attempt_fields(attempt, locked_attempt)
        return locked_attempt


def start_quiz_attempt(
    quiz: Quiz,
    student: User,
    at_time: datetime | None = None,
) -> QuizAttempt:
    """Create a new quiz attempt after verifying eligibility, window, and limits."""
    now = at_time or timezone.now()
    ensure_enrolled_student(student, quiz.course)

    # Commit finalization of any expired open attempts BEFORE enforcing limits
    # so they remain permanently closed even if max_attempts raises below.
    expired_candidates = QuizAttempt.objects.filter(
        quiz=quiz,
        student=student,
        submitted_at__isnull=True,
    ).select_related('quiz')
    for open_att in expired_candidates:
        if is_attempt_expired(open_att, now):
            finalize_expired_attempt(open_att, at_time=now)

    with transaction.atomic():
        ensure_enrolled_student(student, quiz.course)
        if not is_quiz_available(quiz, now):
            raise ValidationError('This quiz is not currently available.')

        existing_attempts = QuizAttempt.objects.select_for_update().filter(
            quiz=quiz,
            student=student,
        )
        if existing_attempts.filter(submitted_at__isnull=True).exists():
            raise ValidationError(
                'You already have an in-progress attempt for this quiz.'
            )

        attempt_count = existing_attempts.count()
        if attempt_count >= quiz.max_attempts:
            raise ValidationError(
                f'Maximum allowed attempts ({quiz.max_attempts}) reached.'
            )

        attempt = QuizAttempt(
            quiz=quiz,
            student=student,
            attempt_number=attempt_count + 1,
        )
        attempt.full_clean()
        attempt.save()
        return attempt


def record_quiz_response(
    attempt: QuizAttempt,
    actor: User,
    question: Question,
    selected_option: QuestionOption | None = None,
    at_time: datetime | None = None,
) -> QuizResponse:
    """
    Record a single student answer for an in-progress quiz attempt.

    Grading snapshots (`is_correct`, `points_awarded`) remain neutral until
    `submit_quiz_attempt()` executes so answers are never leaked prematurely.
    Strictly rejects responses received after the server-calculated deadline.
    """
    now = at_time or timezone.now()
    with transaction.atomic():
        locked_attempt = QuizAttempt.objects.select_for_update().select_related(
            'quiz'
        ).get(pk=attempt.pk)
        if actor.pk != locked_attempt.student_id:
            raise PermissionDenied(
                'You cannot record responses on another student\'s attempt.'
            )
        if locked_attempt.submitted_at is not None:
            raise ValidationError('This quiz attempt has already been submitted.')
        if is_attempt_expired(locked_attempt, now):
            raise ValidationError('The time limit for this quiz attempt has expired.')
        if question.quiz_id != locked_attempt.quiz_id:
            raise ValidationError(
                'This question does not belong to the quiz for this attempt.'
            )
        if selected_option is not None and selected_option.question_id != question.pk:
            raise ValidationError(
                'The selected option does not belong to this question.'
            )
        if QuizResponse.objects.filter(
            attempt=locked_attempt, question=question
        ).exists():
            raise ValidationError(
                'A response for this question has already been recorded.'
            )

        response = QuizResponse(
            attempt=locked_attempt,
            question=question,
            selected_option=selected_option,
            is_correct=False,
            points_awarded=ZERO_SCORE,
        )
        response.full_clean()
        response.save()
        return response


def submit_quiz_attempt(
    attempt: QuizAttempt,
    actor: User,
    at_time: datetime | None = None,
) -> QuizAttempt:
    """
    Submit and automatically grade a single-choice MCQ quiz attempt, storing
    historical score snapshots on both `QuizResponse` and `QuizAttempt`.

    Enforces the server-calculated deadline (`now <= deadline`). For attempts
    already past their deadline, callers must use `finalize_expired_attempt()`
    without recording late answers.
    """
    now = at_time or timezone.now()
    with transaction.atomic():
        locked_attempt = QuizAttempt.objects.select_for_update().select_related(
            'quiz'
        ).get(pk=attempt.pk)

        if actor.pk != locked_attempt.student_id:
            raise PermissionDenied(
                'You cannot submit another student\'s quiz attempt.'
            )
        if locked_attempt.submitted_at is not None:
            raise ValidationError('This quiz attempt has already been submitted.')
        if is_attempt_expired(locked_attempt, now):
            raise ValidationError(
                'The time limit for this quiz attempt has expired.'
            )
        if not is_quiz_available(locked_attempt.quiz, now):
            raise ValidationError(
                'This quiz is no longer available for submission.'
            )

        _grade_and_close_attempt(locked_attempt, now)
        _sync_attempt_fields(attempt, locked_attempt)
        return locked_attempt


def submit_assignment(
    assignment: Assignment,
    student: User,
    submission_text: str = '',
    file_path: str = '',
) -> Submission:
    """Create a student assignment submission with an `is_late` snapshot."""
    with transaction.atomic():
        ensure_enrolled_student(student, assignment.course)
        if not assignment.is_published:
            raise ValidationError('This assignment is not currently published.')
        if not submission_text.strip() and not file_path.strip():
            raise ValidationError(
                'Provide submission text or an attachment file path.'
            )
        if Submission.objects.filter(
            assignment=assignment,
            student=student,
        ).exists():
            raise ValidationError(
                'You have already submitted this assignment.'
            )

        now = timezone.now()
        is_late = bool(assignment.due_date and now > assignment.due_date)

        submission = Submission(
            assignment=assignment,
            student=student,
            submission_text=submission_text,
            file_path=file_path,
            is_late=is_late,
            status=Submission.Status.SUBMITTED,
        )
        submission.full_clean()
        submission.save()
        return submission


def grade_submission(
    submission: Submission,
    grader: User,
    marks_obtained: Decimal,
    feedback: str = '',
    status: str = Submission.Status.GRADED,
) -> Submission:
    """
    Grade a student's assignment submission after verifying grader authority.

    Only an ADMIN or the owning course's INSTRUCTOR may grade; students are
    explicitly blocked from grading their own submissions.
    """
    with transaction.atomic():
        locked_sub = Submission.objects.select_for_update().select_related(
            'assignment__course'
        ).get(pk=submission.pk)

        if grader.pk == locked_sub.student_id:
            raise PermissionDenied('Students cannot grade their own submissions.')
        check_can_manage_course_assessments(grader, locked_sub.assignment.course)

        marks = Decimal(str(marks_obtained)).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        if marks < ZERO_SCORE or marks > locked_sub.assignment.max_marks:
            raise ValidationError(
                {
                    'marks_obtained': (
                        f'Marks must be between 0.00 and '
                        f'{locked_sub.assignment.max_marks}.'
                    )
                }
            )

        locked_sub.marks_obtained = marks
        locked_sub.feedback = feedback
        locked_sub.status = status
        locked_sub.graded_by = grader
        locked_sub.graded_at = timezone.now()
        locked_sub.full_clean()
        locked_sub.save(
            update_fields=[
                'marks_obtained',
                'feedback',
                'status',
                'graded_by',
                'graded_at',
                'updated_at',
            ]
        )

        submission.marks_obtained = locked_sub.marks_obtained
        submission.feedback = locked_sub.feedback
        submission.status = locked_sub.status
        submission.graded_by = locked_sub.graded_by
        submission.graded_at = locked_sub.graded_at
        submission.updated_at = locked_sub.updated_at
        return locked_sub
