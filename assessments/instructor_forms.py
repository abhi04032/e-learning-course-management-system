from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from courses.models import Course, Module

from .models import Assignment, Question, Quiz, Submission


def _instructor_course_qs(user):
    if user.role == 'ADMIN':
        return Course.objects.all().order_by('course_code')
    return Course.objects.filter(instructor=user).order_by('course_code')


class InstructorQuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = [
            'course',
            'module',
            'title',
            'instructions',
            'pass_percent',
            'max_attempts',
            'time_limit_minutes',
            'weight_percent',
            'available_from',
            'available_until',
            'is_published',
        ]
        widgets = {
            'course': forms.Select(attrs={'class': 'lumina-input'}),
            'module': forms.Select(attrs={'class': 'lumina-input'}),
            'title': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'Quiz title'}
            ),
            'instructions': forms.Textarea(
                attrs={'class': 'lumina-input', 'rows': 4, 'placeholder': 'Quiz instructions for students...'}
            ),
            'pass_percent': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0', 'max': '100'}
            ),
            'max_attempts': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'min': '1'}
            ),
            'time_limit_minutes': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'min': '1', 'placeholder': 'Optional (minutes)'}
            ),
            'weight_percent': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0', 'max': '100'}
            ),
            'available_from': forms.DateTimeInput(
                attrs={'class': 'lumina-input font-mono', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'available_until': forms.DateTimeInput(
                attrs={'class': 'lumina-input font-mono', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'is_published': forms.CheckboxInput(
                attrs={'class': 'w-4 h-4 rounded border-light-outline text-primary-deep focus:ring-primary-blue'}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            course_qs = _instructor_course_qs(user)
            self.fields['course'].queryset = course_qs
            self.fields['module'].queryset = Module.objects.filter(
                course__in=course_qs
            ).select_related('course')
        self.fields['available_from'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
        self.fields['available_until'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']


class InstructorQuestionMCQForm(forms.Form):
    """
    Single-choice MCQ editor handling Question + 2..4 QuestionOptions atomically.
    Enforces at least 2 non-empty options and exactly 1 correct answer.
    """

    question_text = forms.CharField(
        label='Question Text',
        widget=forms.Textarea(
            attrs={'class': 'lumina-input', 'rows': 3, 'placeholder': 'Enter the single-choice MCQ prompt...'}
        ),
    )
    points = forms.DecimalField(
        label='Points',
        max_digits=6,
        decimal_places=2,
        min_value=Decimal('0.01'),
        initial=Decimal('1.00'),
        widget=forms.NumberInput(
            attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0.01'}
        ),
    )
    order_index = forms.IntegerField(
        label='Order',
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'lumina-input font-mono', 'min': '1'}),
    )
    option_1 = forms.CharField(
        max_length=500,
        required=True,
        label='Option 1',
        widget=forms.TextInput(attrs={'class': 'lumina-input', 'placeholder': 'Option 1 (required)'}),
    )
    option_2 = forms.CharField(
        max_length=500,
        required=True,
        label='Option 2',
        widget=forms.TextInput(attrs={'class': 'lumina-input', 'placeholder': 'Option 2 (required)'}),
    )
    option_3 = forms.CharField(
        max_length=500,
        required=False,
        label='Option 3',
        widget=forms.TextInput(attrs={'class': 'lumina-input', 'placeholder': 'Option 3 (optional)'}),
    )
    option_4 = forms.CharField(
        max_length=500,
        required=False,
        label='Option 4',
        widget=forms.TextInput(attrs={'class': 'lumina-input', 'placeholder': 'Option 4 (optional)'}),
    )
    correct_option = forms.ChoiceField(
        label='Correct Answer',
        choices=[('1', 'Option 1'), ('2', 'Option 2'), ('3', 'Option 3'), ('4', 'Option 4')],
        widget=forms.Select(attrs={'class': 'lumina-input'}),
    )

    def __init__(self, *args, quiz: Quiz, question: Question | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.quiz = quiz
        self.question = question

    def clean_order_index(self):
        order_idx = self.cleaned_data['order_index']
        qs = Question.objects.filter(quiz=self.quiz, order_index=order_idx)
        if self.question is not None:
            qs = qs.exclude(pk=self.question.pk)
        if qs.exists():
            raise ValidationError(
                f'Order #{order_idx} is already used by another question in this quiz.'
            )
        return order_idx

    def clean(self):
        cleaned = super().clean()
        correct_key = cleaned.get('correct_option')
        non_empty = {}
        for idx in ('1', '2', '3', '4'):
            val = (cleaned.get(f'option_{idx}') or '').strip()
            if val:
                non_empty[idx] = val
        if len(non_empty) < 2:
            raise ValidationError('Please provide at least two non-empty options.')
        if correct_key not in non_empty:
            raise ValidationError(
                'The selected correct answer cannot be an empty option.'
            )
        cleaned['parsed_options'] = [
            (text, idx == correct_key) for idx, text in non_empty.items()
        ]
        return cleaned


class InstructorAssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = [
            'course',
            'module',
            'title',
            'instructions',
            'max_marks',
            'weight_percent',
            'due_date',
            'is_published',
        ]
        widgets = {
            'course': forms.Select(attrs={'class': 'lumina-input'}),
            'module': forms.Select(attrs={'class': 'lumina-input'}),
            'title': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'Assignment title'}
            ),
            'instructions': forms.Textarea(
                attrs={'class': 'lumina-input', 'rows': 5, 'placeholder': 'Detailed instructions and deliverables...'}
            ),
            'max_marks': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0.01'}
            ),
            'weight_percent': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0', 'max': '100'}
            ),
            'due_date': forms.DateTimeInput(
                attrs={'class': 'lumina-input font-mono', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'is_published': forms.CheckboxInput(
                attrs={'class': 'w-4 h-4 rounded border-light-outline text-primary-deep focus:ring-primary-blue'}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            course_qs = _instructor_course_qs(user)
            self.fields['course'].queryset = course_qs
            self.fields['module'].queryset = Module.objects.filter(
                course__in=course_qs
            ).select_related('course')
        self.fields['due_date'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']


class InstructorGradingForm(forms.Form):
    marks_obtained = forms.DecimalField(
        label='Marks Awarded',
        max_digits=6,
        decimal_places=2,
        min_value=Decimal('0.00'),
        widget=forms.NumberInput(
            attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0'}
        ),
    )
    status = forms.ChoiceField(
        label='Submission Status',
        choices=[
            (Submission.Status.GRADED, 'Graded'),
            (Submission.Status.RESUBMIT_REQ, 'Resubmission Requested'),
        ],
        widget=forms.Select(attrs={'class': 'lumina-input'}),
    )
    feedback = forms.CharField(
        label='Written Feedback',
        required=False,
        widget=forms.Textarea(
            attrs={
                'class': 'lumina-input',
                'rows': 5,
                'placeholder': 'Share constructive feedback and next steps for the student...',
            }
        ),
    )

    def __init__(self, *args, max_marks: Decimal, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_marks = max_marks

    def clean_marks_obtained(self):
        marks = self.cleaned_data['marks_obtained']
        if marks > self.max_marks:
            raise ValidationError(
                f'Marks cannot exceed maximum marks ({self.max_marks}).'
            )
        return marks
