from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.models import TimeStampedModel


class Quiz(TimeStampedModel):
    """
    Course- or module-level quiz aligned with DATABASE_DESIGN.md Section 9.9.

    Availability is governed by `is_published`, `available_from`, and
    `available_until`. MVP uses single-choice MCQ questions only.
    """

    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='quizzes',
    )
    module = models.ForeignKey(
        'courses.Module',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quizzes',
    )
    title = models.CharField(max_length=200)
    instructions = models.TextField(blank=True)
    pass_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('50.00'),
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00')),
        ],
    )
    max_attempts = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    time_limit_minutes = models.PositiveIntegerField(null=True, blank=True)
    weight_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00')),
        ],
    )
    is_published = models.BooleanField(default=False)
    available_from = models.DateTimeField(null=True, blank=True)
    available_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'quizzes'
        verbose_name = 'Quiz'
        verbose_name_plural = 'Quizzes'
        ordering = ['course', 'title']
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(pass_percent__gte=Decimal('0.00'))
                    & models.Q(pass_percent__lte=Decimal('100.00'))
                ),
                name='chk_quizzes_pass_percent_range',
            ),
            models.CheckConstraint(
                condition=models.Q(max_attempts__gte=1),
                name='chk_quizzes_max_attempts_pos',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}
        if self.module_id and self.course_id:
            if self.module.course_id != self.course_id:
                errors['module'] = (
                    'The selected module does not belong to this course.'
                )
        if (
            self.available_from
            and self.available_until
            and self.available_until < self.available_from
        ):
            errors['available_until'] = (
                'Closing date cannot be earlier than opening date.'
            )
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.course.course_code} | Quiz: {self.title}"


class Question(TimeStampedModel):
    """
    Single-choice MCQ question belonging to a quiz (DATABASE_DESIGN.md 9.10).
    """

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='questions',
    )
    question_text = models.TextField()
    points = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    order_index = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    class Meta:
        db_table = 'questions'
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'
        ordering = ['quiz', 'order_index']
        constraints = [
            models.UniqueConstraint(
                fields=['quiz', 'order_index'],
                name='uq_questions_quiz_order',
            ),
            models.CheckConstraint(
                condition=models.Q(points__gt=Decimal('0.00')),
                name='chk_questions_points_pos',
            ),
        ]

    def __str__(self) -> str:
        return f"Q{self.order_index} ({self.quiz.title})"


class QuestionOption(models.Model):
    """
    Selectable choice for a single-choice MCQ question (DATABASE_DESIGN.md 9.11).
    """

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options',
    )
    option_text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order_index = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    class Meta:
        db_table = 'question_options'
        verbose_name = 'Question Option'
        verbose_name_plural = 'Question Options'
        ordering = ['question', 'order_index']

    def clean(self) -> None:
        super().clean()
        if self.is_correct and self.question_id:
            qs = QuestionOption.objects.filter(
                question_id=self.question_id,
                is_correct=True,
            )
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(
                    {
                        'is_correct': (
                            'MVP questions are single-choice MCQ: only one '
                            'option may be marked correct per question.'
                        )
                    }
                )

    def __str__(self) -> str:
        return f"Opt {self.order_index}: {self.option_text[:50]}"


class QuizAttempt(models.Model):
    """
    Records a student's attempt at a quiz with historical score snapshots
    (DATABASE_DESIGN.md Section 9.12).

    `submitted_at IS NULL` indicates an in-progress attempt.
    """

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.PROTECT,
        related_name='attempts',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='quiz_attempts',
    )
    attempt_number = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    score_obtained = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    max_score = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    passed = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = 'quiz_attempts'
        verbose_name = 'Quiz Attempt'
        verbose_name_plural = 'Quiz Attempts'
        ordering = ['-started_at']
        indexes = [
            models.Index(
                fields=['student', 'quiz'],
                name='idx_quiz_attempts_stu_quiz',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['quiz', 'student', 'attempt_number'],
                name='uq_quiz_attempts_q_stu_num',
            ),
        ]

    @property
    def is_submitted(self) -> bool:
        return self.submitted_at is not None

    def clean(self) -> None:
        super().clean()
        if self.student_id and self.student.role != 'STUDENT':
            raise ValidationError(
                {'student': 'Only users with the STUDENT role can attempt quizzes.'}
            )

    def __str__(self) -> str:
        return (
            f"{self.student.username} | {self.quiz.title} "
            f"(Attempt #{self.attempt_number})"
        )


class QuizResponse(models.Model):
    """
    Captures one student response per question in a quiz attempt along with
    point-in-time grading snapshots (DATABASE_DESIGN.md Section 9.13).
    """

    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='responses',
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        related_name='responses',
    )
    selected_option = models.ForeignKey(
        QuestionOption,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='selected_in_responses',
    )
    is_correct = models.BooleanField(default=False)
    points_awarded = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('0.00'),
    )

    class Meta:
        db_table = 'quiz_responses'
        verbose_name = 'Quiz Response'
        verbose_name_plural = 'Quiz Responses'
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'question'],
                name='uq_quiz_responses_att_q',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}
        if self.attempt_id and self.question_id:
            if self.question.quiz_id != self.attempt.quiz_id:
                errors['question'] = (
                    'This question does not belong to the quiz for this attempt.'
                )
        if self.selected_option_id and self.question_id:
            if self.selected_option.question_id != self.question_id:
                errors['selected_option'] = (
                    'The selected option does not belong to this question.'
                )
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"Attempt #{self.attempt_id} | Q{self.question.order_index}"


class Assignment(TimeStampedModel):
    """
    Coursework assignment requiring student submission and manual grading
    (DATABASE_DESIGN.md Section 9.14).
    """

    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='assignments',
    )
    module = models.ForeignKey(
        'courses.Module',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assignments',
    )
    title = models.CharField(max_length=200)
    instructions = models.TextField()
    max_marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('100.00'),
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    weight_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00')),
        ],
    )
    due_date = models.DateTimeField(null=True, blank=True, db_index=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        db_table = 'assignments'
        verbose_name = 'Assignment'
        verbose_name_plural = 'Assignments'
        ordering = ['course', 'title']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(max_marks__gt=Decimal('0.00')),
                name='chk_assignments_max_marks_pos',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.module_id and self.course_id:
            if self.module.course_id != self.course_id:
                raise ValidationError(
                    {'module': 'The selected module does not belong to this course.'}
                )

    def __str__(self) -> str:
        return f"{self.course.course_code} | Assignment: {self.title}"


class Submission(models.Model):
    """
    Student assignment submission and instructor grading record
    (DATABASE_DESIGN.md Section 9.15).

    Uses `submitted_at` (creation timestamp), `graded_at`, and `updated_at`
    directly without duplicating `TimeStampedModel` columns.
    """

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        GRADED = 'GRADED', 'Graded'
        RESUBMIT_REQ = 'RESUBMIT_REQ', 'Resubmission Requested'

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.PROTECT,
        related_name='submissions',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='submissions',
    )
    submission_text = models.TextField(blank=True)
    file_path = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Optional relative path for validated uploaded file.',
    )
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    is_late = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )
    marks_obtained = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='graded_submissions',
    )
    graded_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'submissions'
        verbose_name = 'Submission'
        verbose_name_plural = 'Submissions'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(
                fields=['assignment', 'status'],
                name='idx_submissions_asg_status',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['assignment', 'student'],
                name='uq_submissions_asg_student',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}
        if self.student_id and self.student.role != 'STUDENT':
            errors['student'] = (
                'Only users with the STUDENT role can submit assignments.'
            )
        if self.marks_obtained is not None:
            if self.marks_obtained < Decimal('0.00'):
                errors['marks_obtained'] = 'Marks cannot be negative.'
            elif (
                self.assignment_id
                and self.marks_obtained > self.assignment.max_marks
            ):
                errors['marks_obtained'] = (
                    f'Marks cannot exceed maximum marks '
                    f'({self.assignment.max_marks}).'
                )
        if self.graded_by_id:
            if self.graded_by.role not in {'ADMIN', 'INSTRUCTOR'}:
                errors['graded_by'] = (
                    'Only ADMIN or INSTRUCTOR users can grade submissions.'
                )
            elif self.student_id and self.graded_by_id == self.student_id:
                errors['graded_by'] = 'Students cannot grade their own submissions.'
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return (
            f"{self.student.username} -> {self.assignment.title} ({self.status})"
        )
