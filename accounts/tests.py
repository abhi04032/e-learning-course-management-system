from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from core.permissions import admin_required, instructor_required, student_required

from .forms import StudentRegistrationForm
from .models import UserProfile

User = get_user_model()


class UserAndProfileModelTests(TestCase):
    """Unit tests for custom User and UserProfile models."""

    def test_default_role_is_student(self):
        user = User.objects.create_user(
            username='student_one',
            email='student1@example.com',
            password='StrongPassword!2026',
        )
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.is_student)
        self.assertFalse(user.is_instructor)
        self.assertFalse(user.is_admin_role)

    def test_role_helper_properties(self):
        admin_user = User.objects.create_user(
            username='admin_one',
            email='admin1@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        instructor_user = User.objects.create_user(
            username='instructor_one',
            email='instructor1@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.assertTrue(admin_user.is_admin_role)
        self.assertFalse(admin_user.is_instructor)
        self.assertFalse(admin_user.is_student)

        self.assertTrue(instructor_user.is_instructor)
        self.assertFalse(instructor_user.is_admin_role)
        self.assertFalse(instructor_user.is_student)

    def test_password_hashing(self):
        raw_password = 'VeryStrongPassword!2026'
        user = User.objects.create_user(
            username='hashed_user',
            email='hashed@example.com',
            password=raw_password,
        )
        self.assertNotEqual(user.password, raw_password)
        self.assertTrue(user.password.startswith('pbkdf2_sha256$'))
        self.assertTrue(check_password(raw_password, user.password))
        self.assertFalse(check_password('WrongPassword', user.password))

    def test_unique_email_constraint_and_validation(self):
        User.objects.create_user(
            username='user_a',
            email='duplicate@example.com',
            password='StrongPassword!2026',
        )
        duplicate_user = User(
            username='user_b',
            email='duplicate@example.com',
        )
        duplicate_user.set_password('StrongPassword!2026')
        with self.assertRaises(ValidationError):
            duplicate_user.full_clean()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                duplicate_user.save()

    def test_user_profile_creation_and_one_to_one_relation(self):
        user = User.objects.create_user(
            username='profile_user',
            email='profile@example.com',
            password='StrongPassword!2026',
        )
        profile = UserProfile.objects.create(
            user=user,
            phone_number='+91 98765-43210',
            profile_picture='avatars/sample.png',
            bio='Computer science intern.',
            date_of_birth=timezone.localdate() - timedelta(days=365 * 21),
        )
        self.assertEqual(user.profile, profile)
        self.assertEqual(str(profile), 'Profile of profile_user')
        self.assertIsNotNone(profile.created_at)
        self.assertIsNotNone(profile.updated_at)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserProfile.objects.create(user=user)

    def test_user_profile_validation_rejects_future_dob_and_bad_phone(self):
        user = User.objects.create_user(
            username='invalid_profile_user',
            email='invalid@example.com',
            password='StrongPassword!2026',
        )
        profile = UserProfile(
            user=user,
            phone_number='abc-not-a-phone',
            date_of_birth=timezone.localdate() + timedelta(days=1),
        )
        with self.assertRaises(ValidationError) as ctx:
            profile.full_clean()
        self.assertIn('phone_number', ctx.exception.message_dict)
        self.assertIn('date_of_birth', ctx.exception.message_dict)


class AuthFoundationTests(TestCase):
    """Basic tests for registration form and RBAC decorators."""

    def setUp(self):
        self.factory = RequestFactory()
        self.student = User.objects.create_user(
            username='reg_student',
            email='reg_student@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.instructor = User.objects.create_user(
            username='reg_instructor',
            email='reg_instructor@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.admin = User.objects.create_user(
            username='reg_admin',
            email='reg_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )

    def test_registration_form_forces_student_role(self):
        form = StudentRegistrationForm(
            data={
                'username': 'new_learner',
                'email': 'new_learner@example.com',
                'first_name': 'New',
                'last_name': 'Learner',
                'password1': 'SafeLearnerPass!99',
                'password2': 'SafeLearnerPass!99',
                'role': 'ADMIN',  # Attempted privilege escalation must be ignored
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.check_password('SafeLearnerPass!99'))

    def test_role_decorators(self):
        @admin_required
        def admin_view(request):
            return HttpResponse('ok')

        @instructor_required
        def instructor_view(request):
            return HttpResponse('ok')

        @student_required
        def student_view(request):
            return HttpResponse('ok')

        req_student = self.factory.get('/')
        req_student.user = self.student
        self.assertEqual(student_view(req_student).status_code, 200)
        with self.assertRaises(PermissionDenied):
            instructor_view(req_student)
        with self.assertRaises(PermissionDenied):
            admin_view(req_student)

        req_instructor = self.factory.get('/')
        req_instructor.user = self.instructor
        self.assertEqual(instructor_view(req_instructor).status_code, 200)
        with self.assertRaises(PermissionDenied):
            admin_view(req_instructor)

        req_admin = self.factory.get('/')
        req_admin.user = self.admin
        self.assertEqual(admin_view(req_admin).status_code, 200)
        self.assertEqual(instructor_view(req_admin).status_code, 200)


class AuthAndProfileViewTests(TestCase):
    """Stage 3 end-to-end tests for Auth, Role Redirects, RBAC, Profile & CSRF."""

    def setUp(self):
        self.student = User.objects.create_user(
            username='view_student',
            email='view_student@example.com',
            first_name='Alex',
            last_name='Student',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.instructor = User.objects.create_user(
            username='view_instructor',
            email='view_instructor@example.com',
            first_name='Elena',
            last_name='Instructor',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.admin = User.objects.create_user(
            username='view_admin',
            email='view_admin@example.com',
            first_name='Sam',
            last_name='Admin',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )

    def test_auth_pages_render_with_animations_and_controls(self):
        login_resp = self.client.get(reverse('accounts:login'))
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'data-pw-toggle=')
        self.assertContains(login_resp, 'auth-hero-mesh')
        self.assertContains(login_resp, 'Forgot password?')
        self.assertContains(login_resp, 'remember_me')

        reg_resp = self.client.get(reverse('accounts:register'))
        self.assertEqual(reg_resp.status_code, 200)
        self.assertContains(reg_resp, 'reg-pw-meter')
        self.assertContains(reg_resp, 'data-loading-form')

        fp_resp = self.client.get(reverse('accounts:forgot_password'))
        self.assertEqual(fp_resp.status_code, 200)
        self.assertContains(fp_resp, 'Password Recovery')

    def test_student_registration_creates_student_only_and_redirects(self):
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'Maya Patel',
                'email': 'maya.patel@example.com',
                'password1': 'SuperSafePass!2026',
                'password2': 'SuperSafePass!2026',
                'role': 'ADMIN',  # Tampering must be ignored
            },
        )
        self.assertRedirects(resp, reverse('core:student_dashboard'))
        created = User.objects.get(email='maya.patel@example.com')
        self.assertEqual(created.role, User.Role.STUDENT)
        self.assertEqual(created.first_name, 'Maya')
        self.assertEqual(created.last_name, 'Patel')
        self.assertTrue(created.check_password('SuperSafePass!2026'))

    def test_invalid_and_duplicate_email_registration(self):
        # Weak & mismatched passwords
        bad_resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'Test User',
                'email': 'badreg@example.com',
                'password1': '123',
                'password2': '456',
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'lumina-error-shake')
        self.assertFalse(User.objects.filter(email='badreg@example.com').exists())

        # Duplicate email
        dup_resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'Clone',
                'email': 'VIEW_STUDENT@example.com',
                'password1': 'SuperSafePass!2026',
                'password2': 'SuperSafePass!2026',
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'already exists')

    def test_login_valid_invalid_remember_me_and_open_redirect_protection(self):
        # Invalid password
        bad = self.client.post(
            reverse('accounts:login'),
            {'username': 'view_student@example.com', 'password': 'wrong'},
        )
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, 'lumina-error-shake')
        self.assertContains(bad, 'correct email address and password')

        # Role redirects + remember_me=True
        for user, expected_url in (
            (self.student, reverse('core:student_dashboard')),
            (self.instructor, reverse('core:instructor_dashboard')),
            (self.admin, reverse('core:admin_dashboard')),
        ):
            self.client.logout()
            resp = self.client.post(
                reverse('accounts:login'),
                {
                    'username': user.email,
                    'password': 'StrongPassword!2026',
                    'remember_me': 'on',
                    'next': 'https://evil.example.com/steal',
                },
            )
            self.assertRedirects(resp, expected_url)
            self.assertEqual(self.client.session.get_expiry_age(), 1209600)

        # remember_me unchecked -> browser session expiry
        self.client.logout()
        resp = self.client.post(
            reverse('accounts:login'),
            {'username': self.student.email, 'password': 'StrongPassword!2026'},
        )
        self.assertRedirects(resp, reverse('core:student_dashboard'))
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_logout_post_only_and_redirects_home(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)
        resp = self.client.post(reverse('accounts:logout'), follow=True)
        self.assertRedirects(resp, reverse('core:home'))
        self.assertContains(resp, 'signed out safely')
        self.assertFalse(resp.wsgi_request.user.is_authenticated)

    def test_unauthorized_dashboard_access_returns_403_or_login_redirect(self):
        # Unauthenticated redirects to login
        for name in ('core:student_dashboard', 'core:instructor_dashboard', 'core:admin_dashboard'):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('accounts:login'), resp['Location'])

        # Student forbidden from Instructor and Admin dashboards
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse('core:student_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('core:instructor_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('core:admin_dashboard')).status_code, 403)

        # Instructor forbidden from Student and Admin dashboards
        self.client.force_login(self.instructor)
        self.assertEqual(self.client.get(reverse('core:instructor_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('core:student_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('core:admin_dashboard')).status_code, 403)

        # Admin allowed on Admin & Instructor portals, forbidden on Student portal
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('core:admin_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('core:instructor_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('core:student_dashboard')).status_code, 403)

    def test_profile_view_and_update_for_all_roles(self):
        for user in (self.student, self.instructor, self.admin):
            self.client.force_login(user)
            get_resp = self.client.get(reverse('accounts:profile'))
            self.assertEqual(get_resp.status_code, 200)
            self.assertContains(get_resp, user.get_role_display())

            post_resp = self.client.post(
                reverse('accounts:profile'),
                {
                    'first_name': 'Updated',
                    'last_name': user.role.title(),
                    'phone_number': '+91 98765-43210',
                    'profile_picture': 'https://example.com/avatar.png',
                    'bio': f'Bio for {user.role}.',
                    'date_of_birth': '2000-05-15',
                },
                follow=True,
            )
            self.assertEqual(post_resp.status_code, 200)
            self.assertContains(post_resp, 'Your profile has been updated.')
            user.refresh_from_db()
            self.assertEqual(user.first_name, 'Updated')
            self.assertEqual(user.profile.bio, f'Bio for {user.role}.')

    def test_password_change_preserves_session_and_updates_hash(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse('accounts:password_change'),
            {
                'old_password': 'StrongPassword!2026',
                'new_password1': 'BrandNewStrong!2027',
                'new_password2': 'BrandNewStrong!2027',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Your password has been updated securely.')
        self.assertTrue(resp.wsgi_request.user.is_authenticated)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password('BrandNewStrong!2027'))

    def test_csrf_enforced_on_auth_and_profile_endpoints(self):
        csrf_client = Client(enforce_csrf_checks=True)
        for name in ('accounts:login', 'accounts:register', 'accounts:logout', 'accounts:profile', 'accounts:password_change'):
            resp = csrf_client.post(reverse(name), {})
            self.assertEqual(resp.status_code, 403, f'CSRF not enforced on {name}')
