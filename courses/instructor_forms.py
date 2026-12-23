from django import forms
from django.utils.text import slugify

from .models import Category, Course, Lesson, Module


class InstructorCourseForm(forms.ModelForm):
    """
    Create/edit Course form for Instructors & Admins.

    SECURITY: `instructor` is intentionally excluded so ownership is always
    enforced server-side from `request.user` (never trusted from POST data).
    """

    class Meta:
        model = Course
        fields = [
            'category',
            'course_code',
            'title',
            'slug',
            'description',
            'level',
            'status',
            'duration_hours',
            'thumbnail_path',
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'lumina-input'}),
            'course_code': forms.TextInput(
                attrs={'class': 'lumina-input font-mono', 'placeholder': 'e.g. PY-101'}
            ),
            'title': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'Course title'}
            ),
            'slug': forms.TextInput(
                attrs={'class': 'lumina-input font-mono', 'placeholder': 'auto-generated-from-title'}
            ),
            'description': forms.Textarea(
                attrs={
                    'class': 'lumina-input',
                    'rows': 5,
                    'placeholder': 'Describe learning outcomes, syllabus overview, and prerequisites...',
                }
            ),
            'level': forms.Select(attrs={'class': 'lumina-input'}),
            'status': forms.Select(attrs={'class': 'lumina-input'}),
            'duration_hours': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'step': '0.5', 'min': '0'}
            ),
            'thumbnail_path': forms.TextInput(
                attrs={
                    'class': 'lumina-input font-mono',
                    'placeholder': 'Optional static path or image URL (uploads arrive later)',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = False
        self.fields['category'].queryset = Category.objects.filter(is_active=True)

    def clean(self):
        cleaned = super().clean()
        title = cleaned.get('title')
        slug = (cleaned.get('slug') or '').strip()
        if not slug and title:
            base = slugify(title)
            candidate = base or 'course'
            idx = 1
            qs = Course.objects.all()
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            while qs.filter(slug=candidate).exists():
                idx += 1
                candidate = f'{base}-{idx}'
            cleaned['slug'] = candidate
        return cleaned


class InstructorModuleForm(forms.ModelForm):
    class Meta:
        model = Module
        fields = ['title', 'description', 'order_index', 'is_published']
        widgets = {
            'title': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'Module title'}
            ),
            'description': forms.Textarea(
                attrs={'class': 'lumina-input', 'rows': 3, 'placeholder': 'Optional summary...'}
            ),
            'order_index': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'min': '1'}
            ),
            'is_published': forms.CheckboxInput(
                attrs={'class': 'w-4 h-4 rounded border-light-outline text-primary-deep focus:ring-primary-blue'}
            ),
        }


class InstructorLessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = [
            'title',
            'lesson_type',
            'content',
            'video_url',
            'attachment_path',
            'duration_minutes',
            'order_index',
            'is_published',
        ]
        widgets = {
            'title': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'Lesson title'}
            ),
            'lesson_type': forms.Select(attrs={'class': 'lumina-input'}),
            'content': forms.Textarea(
                attrs={
                    'class': 'lumina-input',
                    'rows': 6,
                    'placeholder': 'Lesson body text (required for TEXT lessons)...',
                }
            ),
            'video_url': forms.URLInput(
                attrs={'class': 'lumina-input', 'placeholder': 'https://... (required for VIDEO_LINK)'}
            ),
            'attachment_path': forms.TextInput(
                attrs={'class': 'lumina-input font-mono', 'placeholder': 'path/to/slides.pdf (required for DOCUMENT)'}
            ),
            'duration_minutes': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'min': '0'}
            ),
            'order_index': forms.NumberInput(
                attrs={'class': 'lumina-input font-mono', 'min': '1'}
            ),
            'is_published': forms.CheckboxInput(
                attrs={'class': 'w-4 h-4 rounded border-light-outline text-primary-deep focus:ring-primary-blue'}
            ),
        }
