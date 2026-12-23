from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied

from accounts.models import User


def role_required(*allowed_roles):
    """
    Decorator for function-based views enforcing authentication and LMS role.

    Unauthenticated users are redirected to the login page by Django's
    `login_required`; authenticated users with a different role receive HTTP 403.
    """

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if request.user.role not in allowed_roles:
                raise PermissionDenied(
                    'You do not have permission to access this resource.'
                )
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator


def admin_required(view_func):
    return role_required(User.Role.ADMIN)(view_func)


def instructor_required(view_func):
    return role_required(User.Role.INSTRUCTOR, User.Role.ADMIN)(view_func)


def student_required(view_func):
    return role_required(User.Role.STUDENT)(view_func)


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin for class-based views enforcing authentication and LMS role.

    Sets `raise_exception = True` so authenticated users with the wrong role
    receive HTTP 403 instead of being redirected back to the login page.
    """

    allowed_roles: tuple[str, ...] = ()
    raise_exception = True

    def test_func(self) -> bool:
        user = self.request.user
        return bool(user.is_authenticated and user.role in self.allowed_roles)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            self.raise_exception = False
        return super().handle_no_permission()


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.ADMIN,)


class InstructorRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.INSTRUCTOR, User.Role.ADMIN)


class StudentRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.STUDENT,)
