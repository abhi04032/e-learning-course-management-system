from django import forms
from django.core.exceptions import ValidationError
from django.utils.text import slugify

from accounts.models import User
from courses.models import Category


class AdminUserUpdateForm(forms.ModelForm):
    """
    Secure administrator user management form.

    SECURITY: Intentionally excludes `password`, `is_superuser`, `groups`,
    and `user_permissions` (sensitive Django privilege fields remain under
    Django `/admin/` superuser control). Self-demotion, self-deactivation,
    and last-active-admin removal are blocked server-side.
    """

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'role', 'is_active')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'lumina-input'}),
            'last_name': forms.TextInput(attrs={'class': 'lumina-input'}),
            'email': forms.EmailInput(attrs={'class': 'lumina-input'}),
            'role': forms.Select(attrs={'class': 'lumina-input'}),
            'is_active': forms.CheckboxInput(
                attrs={'class': 'w-4 h-4 rounded border-light-outline text-primary-deep focus:ring-primary-blue'}
            ),
        }

    def __init__(self, *args, actor: User, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('Another account already uses this email address.')
        return email

    def clean(self):
        cleaned = super().clean()
        target = self.instance
        new_role = cleaned.get('role')
        new_active = cleaned.get('is_active')

        if target.pk == self.actor.pk:
            if new_active is False:
                raise ValidationError('You cannot deactivate your own admin account.')
            if new_role != User.Role.ADMIN:
                raise ValidationError('You cannot remove your own ADMIN role.')

        # Prevent removing or deactivating the last active ADMIN
        if target.role == User.Role.ADMIN and target.is_active:
            losing_admin = (new_role != User.Role.ADMIN) or (new_active is False)
            if losing_admin:
                other_active_admins = User.objects.filter(
                    role=User.Role.ADMIN, is_active=True
                ).exclude(pk=target.pk).count()
                if other_active_admins == 0:
                    raise ValidationError(
                        'Cannot deactivate or demote the last active ADMIN account.'
                    )
        return cleaned


class AdminCategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'slug', 'description', 'is_active')
        widgets = {
            'name': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'e.g. Data Science'}
            ),
            'slug': forms.TextInput(
                attrs={'class': 'lumina-input font-mono', 'placeholder': 'auto-generated-from-name'}
            ),
            'description': forms.Textarea(
                attrs={'class': 'lumina-input', 'rows': 4, 'placeholder': 'Optional description...'}
            ),
            'is_active': forms.CheckboxInput(
                attrs={'class': 'w-4 h-4 rounded border-light-outline text-primary-deep focus:ring-primary-blue'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = False

    def clean(self):
        cleaned = super().clean()
        name = (cleaned.get('name') or '').strip()
        slug = (cleaned.get('slug') or '').strip()
        if not slug and name:
            base = slugify(name) or 'category'
            candidate = base
            idx = 1
            qs = Category.objects.all()
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            while qs.filter(slug=candidate).exists():
                idx += 1
                candidate = f'{base}-{idx}'
            cleaned['slug'] = candidate
        return cleaned
