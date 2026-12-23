from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    LuminaPasswordChangeForm,
    PublicStudentRegistrationForm,
    UserIdentityForm,
    UserLoginForm,
    UserProfileForm,
)
from .models import UserProfile


def _get_role_dashboard_url(user) -> str:
    if user.role == 'ADMIN':
        return reverse('core:admin_dashboard')
    if user.role == 'INSTRUCTOR':
        return reverse('core:instructor_dashboard')
    return reverse('core:student_dashboard')


def login_view(request):
    """Email-based login with Remember Me, CSRF protection, and role redirect."""
    if request.user.is_authenticated:
        return redirect(_get_role_dashboard_url(request.user))

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if form.cleaned_data.get('remember_me'):
                request.session.set_expiry(1209600)  # 14 days
            else:
                request.session.set_expiry(0)  # Browser session

            messages.success(
                request,
                f'Welcome back, {user.get_full_name() or user.username}!',
            )
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect(_get_role_dashboard_url(user))
    else:
        form = UserLoginForm(request)

    return render(
        request,
        'accounts/login.html',
        {'form': form, 'next': next_url},
    )


def register_view(request):
    """
    Public student self-registration.
    Strictly forces role=STUDENT inside PublicStudentRegistrationForm.save().
    """
    if request.user.is_authenticated:
        return redirect(_get_role_dashboard_url(request.user))

    if request.method == 'POST':
        form = PublicStudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f'Welcome to Lumina LMS, {user.get_full_name() or user.username}! '
                'Your student account has been created.',
            )
            return redirect('core:student_dashboard')
    else:
        form = PublicStudentRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@require_POST
@login_required
def logout_view(request):
    """Secure POST-only Django logout with confirmation toast."""
    logout(request)
    messages.info(request, 'You have been signed out safely.')
    return redirect('core:home')


def forgot_password_view(request):
    """
    Informational Forgot Password page.
    SMTP email reset is deferred until email settings are configured in .env.
    """
    return render(request, 'accounts/forgot_password.html')


@login_required
def profile_view(request):
    """
    Role-aware Profile view & editor for Student, Instructor, and Admin users.
    Reuses existing User and UserProfile models (get_or_create safely).
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        identity_form = UserIdentityForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=profile)
        if identity_form.is_valid() and profile_form.is_valid():
            identity_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:profile')
    else:
        identity_form = UserIdentityForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)

    return render(
        request,
        'accounts/profile.html',
        {
            'profile': profile,
            'identity_form': identity_form,
            'profile_form': profile_form,
            'active_tab': 'profile',
        },
    )


@login_required
def password_change_view(request):
    """Secure password change using Django's built-in PasswordChangeForm."""
    if request.method == 'POST':
        form = LuminaPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password has been updated securely.')
            return redirect('accounts:password_change')
    else:
        form = LuminaPasswordChangeForm(request.user)

    return render(
        request,
        'accounts/password_change.html',
        {
            'form': form,
            'active_tab': 'security',
        },
    )
