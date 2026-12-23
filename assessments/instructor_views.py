from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Max, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.permissions import instructor_required
from courses.models import Course

from .instructor_forms import (
    InstructorAssignmentForm,
    InstructorGradingForm,
    InstructorQuestionMCQForm,
    InstructorQuizForm,
)
from .models import Assignment, Question, QuestionOption, Quiz, Submission
from .services import check_can_manage_course_assessments, grade_submission


def _owned_courses_qs(user):
    if user.role == 'ADMIN':
        return Course.objects.all()
    return Course.objects.filter(instructor=user)


@instructor_required
def quiz_list(request):
    owned_courses = _owned_courses_qs(request.user).order_by('course_code')
    qs = (
        Quiz.objects.filter(course__in=owned_courses)
        .select_related('course', 'module')
        .annotate(
            question_count=Count('questions', distinct=True),
            attempt_count=Count('attempts', distinct=True),
        )
        .order_by('-created_at')
    )

    search_query = request.GET.get('q', '').strip()
    course_filter = request.GET.get('course', '').strip()
    pub_filter = request.GET.get('status', '').strip().lower()

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query) | Q(course__title__icontains=search_query)
        )
    if course_filter.isdigit():
        selected = owned_courses.filter(pk=int(course_filter)).first()
        if selected is None:
            raise PermissionDenied('You do not own the selected course.')
        qs = qs.filter(course=selected)
    if pub_filter == 'published':
        qs = qs.filter(is_published=True)
    elif pub_filter == 'draft':
        qs = qs.filter(is_published=False)

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'instructor/quiz_list.html',
        {
            'page_obj': page_obj,
            'courses': owned_courses,
            'search_query': search_query,
            'course_filter': course_filter,
            'pub_filter': pub_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@instructor_required
def quiz_create(request):
    if request.method == 'POST':
        form = InstructorQuizForm(request.POST, user=request.user)
        if form.is_valid():
            quiz = form.save(commit=False)
            check_can_manage_course_assessments(request.user, quiz.course)
            quiz.full_clean()
            quiz.save()
            messages.success(request, f'Quiz "{quiz.title}" created.')
            return redirect('instructor:quiz_detail', pk=quiz.pk)
    else:
        initial = {}
        course_pk = request.GET.get('course', '').strip()
        if course_pk.isdigit():
            c = _owned_courses_qs(request.user).filter(pk=int(course_pk)).first()
            if c:
                initial['course'] = c.pk
        form = InstructorQuizForm(user=request.user, initial=initial)

    return render(
        request,
        'instructor/quiz_form.html',
        {'form': form, 'is_edit': False},
    )


@instructor_required
def quiz_edit(request, pk: int):
    quiz = get_object_or_404(Quiz.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, quiz.course)

    if request.method == 'POST':
        form = InstructorQuizForm(request.POST, instance=quiz, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            check_can_manage_course_assessments(request.user, updated.course)
            updated.full_clean()
            updated.save()
            messages.success(request, f'Quiz "{updated.title}" updated.')
            return redirect('instructor:quiz_detail', pk=updated.pk)
    else:
        form = InstructorQuizForm(instance=quiz, user=request.user)

    return render(
        request,
        'instructor/quiz_form.html',
        {'form': form, 'quiz': quiz, 'is_edit': True},
    )


@require_POST
@instructor_required
def quiz_toggle_publish(request, pk: int):
    quiz = get_object_or_404(Quiz.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, quiz.course)
    quiz.is_published = not quiz.is_published
    quiz.save(update_fields=['is_published', 'updated_at'])
    label = 'published' if quiz.is_published else 'unpublished'
    messages.success(request, f'Quiz "{quiz.title}" {label}.')
    return redirect('instructor:quiz_detail', pk=quiz.pk)


@instructor_required
def quiz_detail(request, pk: int):
    quiz = get_object_or_404(
        Quiz.objects.select_related('course', 'module'), pk=pk
    )
    check_can_manage_course_assessments(request.user, quiz.course)
    questions = list(
        quiz.questions.prefetch_related('options').order_by('order_index')
    )
    attempt_count = quiz.attempts.count()
    return render(
        request,
        'instructor/quiz_detail.html',
        {
            'quiz': quiz,
            'questions': questions,
            'attempt_count': attempt_count,
        },
    )


@instructor_required
def question_create(request, quiz_pk: int):
    quiz = get_object_or_404(Quiz.objects.select_related('course'), pk=quiz_pk)
    check_can_manage_course_assessments(request.user, quiz.course)
    next_order = (quiz.questions.aggregate(m=Max('order_index'))['m'] or 0) + 1

    if request.method == 'POST':
        form = InstructorQuestionMCQForm(request.POST, quiz=quiz)
        if form.is_valid():
            with transaction.atomic():
                question = Question.objects.create(
                    quiz=quiz,
                    question_text=form.cleaned_data['question_text'],
                    points=form.cleaned_data['points'],
                    order_index=form.cleaned_data['order_index'],
                )
                for idx, (opt_text, is_corr) in enumerate(
                    form.cleaned_data['parsed_options'], start=1
                ):
                    opt = QuestionOption(
                        question=question,
                        option_text=opt_text,
                        is_correct=is_corr,
                        order_index=idx,
                    )
                    opt.full_clean()
                    opt.save()
            messages.success(request, 'MCQ question added to quiz.')
            return redirect('instructor:quiz_detail', pk=quiz.pk)
    else:
        form = InstructorQuestionMCQForm(
            quiz=quiz, initial={'order_index': next_order, 'correct_option': '1'}
        )

    return render(
        request,
        'instructor/question_form.html',
        {'form': form, 'quiz': quiz, 'is_edit': False},
    )


@instructor_required
def question_edit(request, pk: int):
    question = get_object_or_404(
        Question.objects.select_related('quiz', 'quiz__course'), pk=pk
    )
    quiz = question.quiz
    check_can_manage_course_assessments(request.user, quiz.course)
    existing_opts = list(question.options.order_by('order_index'))

    if request.method == 'POST':
        form = InstructorQuestionMCQForm(
            request.POST, quiz=quiz, question=question
        )
        if form.is_valid():
            try:
                with transaction.atomic():
                    question.question_text = form.cleaned_data['question_text']
                    question.points = form.cleaned_data['points']
                    question.order_index = form.cleaned_data['order_index']
                    question.full_clean()
                    question.save()

                    # Clear existing is_correct flags first so single-choice clean() succeeds
                    QuestionOption.objects.filter(question=question).update(
                        is_correct=False
                    )
                    parsed = form.cleaned_data['parsed_options']
                    for idx, (opt_text, is_corr) in enumerate(parsed, start=1):
                        if idx <= len(existing_opts):
                            opt = existing_opts[idx - 1]
                            opt.option_text = opt_text
                            opt.is_correct = is_corr
                            opt.order_index = idx
                            opt.full_clean()
                            opt.save()
                        else:
                            opt = QuestionOption(
                                question=question,
                                option_text=opt_text,
                                is_correct=is_corr,
                                order_index=idx,
                            )
                            opt.full_clean()
                            opt.save()
                    # Delete excess options no longer provided
                    if len(existing_opts) > len(parsed):
                        for extra in existing_opts[len(parsed):]:
                            extra.delete()
                messages.success(request, 'MCQ question updated.')
                return redirect('instructor:quiz_detail', pk=quiz.pk)
            except ProtectedError:
                messages.error(
                    request,
                    'Cannot remove an option that is already referenced by a student quiz response.',
                )
    else:
        initial = {
            'question_text': question.question_text,
            'points': question.points,
            'order_index': question.order_index,
            'correct_option': '1',
        }
        for idx, opt in enumerate(existing_opts[:4], start=1):
            initial[f'option_{idx}'] = opt.option_text
            if opt.is_correct:
                initial['correct_option'] = str(idx)
        form = InstructorQuestionMCQForm(
            quiz=quiz, question=question, initial=initial
        )

    return render(
        request,
        'instructor/question_form.html',
        {'form': form, 'quiz': quiz, 'question': question, 'is_edit': True},
    )


@require_POST
@instructor_required
def question_delete(request, pk: int):
    question = get_object_or_404(
        Question.objects.select_related('quiz', 'quiz__course'), pk=pk
    )
    check_can_manage_course_assessments(request.user, question.quiz.course)
    quiz_pk = question.quiz_id
    try:
        question.delete()
        messages.success(request, 'Question deleted.')
    except ProtectedError:
        messages.error(
            request,
            'Cannot delete this question because student quiz responses already reference it.',
        )
    return redirect('instructor:quiz_detail', pk=quiz_pk)


@instructor_required
def assignment_list(request):
    owned_courses = _owned_courses_qs(request.user).order_by('course_code')
    qs = (
        Assignment.objects.filter(course__in=owned_courses)
        .select_related('course', 'module')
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
        )
        .order_by('-created_at')
    )

    search_query = request.GET.get('q', '').strip()
    course_filter = request.GET.get('course', '').strip()
    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query) | Q(course__title__icontains=search_query)
        )
    if course_filter.isdigit():
        selected = owned_courses.filter(pk=int(course_filter)).first()
        if selected is None:
            raise PermissionDenied('You do not own the selected course.')
        qs = qs.filter(course=selected)

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'instructor/assignment_list.html',
        {
            'page_obj': page_obj,
            'courses': owned_courses,
            'search_query': search_query,
            'course_filter': course_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@instructor_required
def assignment_create(request):
    if request.method == 'POST':
        form = InstructorAssignmentForm(request.POST, user=request.user)
        if form.is_valid():
            asg = form.save(commit=False)
            check_can_manage_course_assessments(request.user, asg.course)
            asg.full_clean()
            asg.save()
            messages.success(request, f'Assignment "{asg.title}" created.')
            return redirect('instructor:assignment_list')
    else:
        initial = {}
        course_pk = request.GET.get('course', '').strip()
        if course_pk.isdigit():
            c = _owned_courses_qs(request.user).filter(pk=int(course_pk)).first()
            if c:
                initial['course'] = c.pk
        form = InstructorAssignmentForm(user=request.user, initial=initial)

    return render(
        request,
        'instructor/assignment_form.html',
        {'form': form, 'is_edit': False},
    )


@instructor_required
def assignment_edit(request, pk: int):
    asg = get_object_or_404(Assignment.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, asg.course)

    if request.method == 'POST':
        form = InstructorAssignmentForm(
            request.POST, instance=asg, user=request.user
        )
        if form.is_valid():
            updated = form.save(commit=False)
            check_can_manage_course_assessments(request.user, updated.course)
            updated.full_clean()
            updated.save()
            messages.success(request, f'Assignment "{updated.title}" updated.')
            return redirect('instructor:assignment_list')
    else:
        form = InstructorAssignmentForm(instance=asg, user=request.user)

    return render(
        request,
        'instructor/assignment_form.html',
        {'form': form, 'assignment': asg, 'is_edit': True},
    )


@require_POST
@instructor_required
def assignment_toggle_publish(request, pk: int):
    asg = get_object_or_404(Assignment.objects.select_related('course'), pk=pk)
    check_can_manage_course_assessments(request.user, asg.course)
    asg.is_published = not asg.is_published
    asg.save(update_fields=['is_published', 'updated_at'])
    label = 'published' if asg.is_published else 'unpublished'
    messages.success(request, f'Assignment "{asg.title}" {label}.')
    return redirect('instructor:assignment_list')


@instructor_required
def submission_list(request):
    owned_courses = _owned_courses_qs(request.user).order_by('course_code')
    qs = (
        Submission.objects.filter(assignment__course__in=owned_courses)
        .select_related('student', 'assignment', 'assignment__course', 'graded_by')
        .order_by('-submitted_at')
    )

    course_filter = request.GET.get('course', '').strip()
    status_filter = request.GET.get('status', '').strip().upper()
    if course_filter.isdigit():
        selected = owned_courses.filter(pk=int(course_filter)).first()
        if selected is None:
            raise PermissionDenied('You do not own the selected course.')
        qs = qs.filter(assignment__course=selected)
    if status_filter in {c[0] for c in Submission.Status.choices}:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'instructor/submission_list.html',
        {
            'page_obj': page_obj,
            'courses': owned_courses,
            'course_filter': course_filter,
            'status_filter': status_filter,
            'query_string': query_params.urlencode(),
            'total_results': paginator.count,
        },
    )


@instructor_required
def submission_grade(request, pk: int):
    submission = get_object_or_404(
        Submission.objects.select_related(
            'student', 'assignment', 'assignment__course', 'graded_by'
        ),
        pk=pk,
    )
    check_can_manage_course_assessments(
        request.user, submission.assignment.course
    )

    if request.method == 'POST':
        form = InstructorGradingForm(
            request.POST, max_marks=submission.assignment.max_marks
        )
        if form.is_valid():
            try:
                grade_submission(
                    submission,
                    request.user,
                    marks_obtained=form.cleaned_data['marks_obtained'],
                    feedback=form.cleaned_data['feedback'],
                    status=form.cleaned_data['status'],
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(
                    request,
                    f'Saved grade for {submission.student.get_full_name() or submission.student.username} ({submission.marks_obtained} / {submission.assignment.max_marks}).',
                )
                return redirect('instructor:submission_list')
    else:
        form = InstructorGradingForm(
            max_marks=submission.assignment.max_marks,
            initial={
                'marks_obtained': submission.marks_obtained,
                'status': submission.status
                if submission.status in (Submission.Status.GRADED, Submission.Status.RESUBMIT_REQ)
                else Submission.Status.GRADED,
                'feedback': submission.feedback,
            },
        )

    return render(
        request,
        'instructor/submission_grade.html',
        {
            'submission': submission,
            'assignment': submission.assignment,
            'form': form,
        },
    )
