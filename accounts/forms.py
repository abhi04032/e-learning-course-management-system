import re

from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)
from django.utils.text import slugify

from .models import User, UserProfile


class StudentRegistrationForm(UserCreationForm):
    """
    Existing registration form preserved for backward compatibility and tests.
    Always assigns the STUDENT role on save.
    """

    email = forms.EmailField(required=True, max_length=254)
    first_name = forms.CharField(required=False, max_length=150)
    last_name = forms.CharField(required=False, max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = User.Role.STUDENT
        if commit:
            user.save()
        return user


class PublicStudentRegistrationForm(UserCreationForm):
    """
    Frontend Student Registration form (Full Name, Email, Password, Confirm).

    Generates a unique `username` automatically from the email prefix and
    strictly forces `role = User.Role.STUDENT` so public callers can never
    create ADMIN or INSTRUCTOR accounts.
    """

    full_name = forms.CharField(
        required=True,
        min_length=2,
        max_length=150,
        label='Full Name',
        widget=forms.TextInput(
            attrs={
                'class': 'lumina-input pl-10',
                'placeholder': 'Alex Morgan',
                'autocomplete': 'name',
            }
        ),
    )
    email = forms.EmailField(
        required=True,
        max_length=254,
        label='Email Address',
        widget=forms.EmailInput(
            attrs={
                'class': 'lumina-input pl-10',
                'placeholder': 'alex@example.com',
                'autocomplete': 'email',
            }
        ),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('full_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].label = 'Password'
        self.fields['password1'].widget.attrs.update(
            {
                'class': 'lumina-input pl-10 pr-11',
                'placeholder': 'Create a strong password',
                'autocomplete': 'new-password',
                'data-pw-strength': 'reg-pw-meter',
            }
        )
        self.fields['password2'].label = 'Confirm Password'
        self.fields['password2'].widget.attrs.update(
            {
                'class': 'lumina-input pl-10 pr-11',
                'placeholder': 'Re-enter your password',
                'autocomplete': 'new-password',
            }
        )

    def clean_email(self) -> str:
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email address already exists.'
            )
        return email

    def _generate_unique_username(self, email: str) -> str:
        local_part = email.split('@', 1)[0]
        base = slugify(re.sub(r'[^a-zA-Z0-9._-]+', '-', local_part))[:130] or 'learner'
        candidate = base
        counter = 1
        while User.objects.filter(username__iexact=candidate).exists():
            candidate = f'{base}_{counter}'
            counter += 1
        return candidate

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        full_name = self.cleaned_data['full_name'].strip()
        parts = full_name.split(None, 1)
        user.first_name = parts[0][:150]
        user.last_name = parts[1][:150] if len(parts) > 1 else ''
        user.email = self.cleaned_data['email']
        user.username = self._generate_unique_username(user.email)
        user.role = User.Role.STUDENT  # Enforce STUDENT role unconditionally
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    """
    Login form reusing Django's AuthenticationForm while allowing learners,
    instructors, and admins to sign in with their Email Address (or username).
    """

    username = forms.CharField(
        label='Email Address',
        widget=forms.EmailInput(
            attrs={
                'class': 'lumina-input pl-10',
                'placeholder': 'you@example.com',
                'autocomplete': 'email',
                'autofocus': True,
            }
        ),
    )
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'lumina-input pl-10 pr-11',
                'placeholder': 'Enter your password',
                'autocomplete': 'current-password',
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        label='Remember me for 14 days',
        widget=forms.CheckboxInput(
            attrs={
                'class': 'rounded border-light-outline text-primary-deep focus:ring-primary-blue',
            }
        ),
    )

    error_messages = {
        'invalid_login': (
            'Please enter a correct email address and password. '
            'Note that passwords are case-sensitive.'
        ),
        'inactive': 'This account is inactive. Please contact an administrator.',
    }

    def clean(self):
        identifier = (self.cleaned_data.get('username') or '').strip()
        if identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user is not None:
                self.cleaned_data['username'] = matched_user.username
        return super().clean()


class UserIdentityForm(forms.ModelForm):
    """Editable basic identity fields on the existing User model."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name')
        widgets = {
            'first_name': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'First name'}
            ),
            'last_name': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': 'Last name'}
            ),
        }


class UserProfileForm(forms.ModelForm):
    """Form for editing optional UserProfile attributes."""

    class Meta:
        model = UserProfile
        fields = ('phone_number', 'profile_picture', 'bio', 'date_of_birth')
        widgets = {
            'phone_number': forms.TextInput(
                attrs={'class': 'lumina-input', 'placeholder': '+91 98765-43210'}
            ),
            'profile_picture': forms.TextInput(
                attrs={
                    'class': 'lumina-input',
                    'placeholder': 'Optional image path or URL',
                }
            ),
            'bio': forms.Textarea(
                attrs={
                    'class': 'lumina-input',
                    'rows': 3,
                    'placeholder': 'Share a short bio about your learning or teaching focus...',
                }
            ),
            'date_of_birth': forms.DateInput(
                attrs={'type': 'date', 'class': 'lumina-input'}
            ),
        }


class LuminaPasswordChangeForm(PasswordChangeForm):
    """Styled subclass of Django's built-in PasswordChangeForm."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            attrs = {
                'class': 'lumina-input pl-10 pr-11',
                'autocomplete': (
                    'current-password' if name == 'old_password' else 'new-password'
                ),
            }
            if name == 'new_password1':
                attrs['data-pw-strength'] = 'change-pw-meter'
            field.widget.attrs.update(attrs)
