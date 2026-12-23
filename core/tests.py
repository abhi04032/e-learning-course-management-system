from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import Client, TestCase
from django.urls import reverse

from assessments.models import Assignment, Question, QuestionOption, Quiz, Submission
from assessments.services import (
    record_quiz_response,
    start_quiz_attempt,
    submit_assignment,
    submit_quiz_attempt,
)
from courses.models import Category, Course, Lesson, Module
from enrollments.models import Enrollment

User = get_user_model()


class PublicPagesAndFrontendTests(TestCase):
    """Tests for Stage 1 & Stage 2 public pages, filters, ContactForm, CSRF, and static assets."""

    def setUp(self):
        self.instructor = User.objects.create_user(
            username='ui_instructor',
            email='ui_instructor@example.com',
            first_name='Elena',
            last_name='Rostova',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.student = User.objects.create_user(
            username='ui_student',
            email='ui_student@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.cat_arch = Category.objects.create(
            name='Architecture', slug='architecture'
        )
        self.cat_ai = Category.objects.create(
            name='AI Engineering', slug='ai-engineering'
        )
        self.pub_course = Course.objects.create(
            category=self.cat_arch,
            instructor=self.instructor,
            course_code='ARCH-101',
            title='Distributed Systems',
            slug='distributed-systems',
            description='Learn replication and consensus.',
            level=Course.Level.INTERMEDIATE,
            status=Course.Status.PUBLISHED,
            duration_hours=Decimal('12.50'),
        )
        self.draft_course = Course.objects.create(
            category=self.cat_ai,
            instructor=self.instructor,
            course_code='AI-999',
            title='Secret Draft Course',
            slug='secret-draft-course',
            description='Must not appear publicly.',
            level=Course.Level.ADVANCED,
            status=Course.Status.DRAFT,
        )
        self.mod = Module.objects.create(
            course=self.pub_course, title='Foundations', order_index=1
        )
        Lesson.objects.create(
            module=self.mod,
            title='Ordering & Clocks',
            content='Lamport clocks overview.',
            duration_minutes=20,
            order_index=1,
            is_published=True,
        )
        Lesson.objects.create(
            module=self.mod,
            title='Unpublished Lesson',
            content='Hidden draft.',
            duration_minutes=15,
            order_index=2,
            is_published=False,
        )
        Enrollment.objects.create(student=self.student, course=self.pub_course)

    def test_home_about_and_contact_pages_return_200(self):
        for name in ('core:home', 'core:about', 'core:contact'):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'Lumina LMS')

    def test_home_shows_published_course_and_hides_draft(self):
        resp = self.client.get(reverse('core:home'))
        self.assertContains(resp, 'Distributed Systems')
        self.assertNotContains(resp, 'Secret Draft Course')
        self.assertContains(resp, 'data-counter="1"')

    def test_catalog_search_category_and_level_filters(self):
        url = reverse('courses:catalog')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Distributed Systems')
        self.assertNotContains(resp, 'Secret Draft Course')

        # Category match vs miss
        self.assertContains(
            self.client.get(url, {'category': 'architecture'}),
            'Distributed Systems',
        )
        self.assertNotContains(
            self.client.get(url, {'category': 'ai-engineering'}),
            'Distributed Systems',
        )

        # Level match vs miss
        self.assertContains(
            self.client.get(url, {'level': 'INTERMEDIATE'}),
            'Distributed Systems',
        )
        self.assertContains(
            self.client.get(url, {'level': 'BEGINNER'}),
            'No Matching Courses',
        )

        # Search query
        self.assertContains(
            self.client.get(url, {'q': 'Rostova'}),
            'Distributed Systems',
        )

    def test_course_detail_published_vs_draft_404(self):
        resp = self.client.get(
            reverse('courses:detail', args=[self.pub_course.slug])
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Ordering &amp; Clocks')
        self.assertNotContains(resp, 'Unpublished Lesson')
        self.assertContains(resp, '1 Lesson')
        self.assertContains(resp, '1 Enrolled')

        draft_resp = self.client.get(
            reverse('courses:detail', args=[self.draft_course.slug])
        )
        self.assertEqual(draft_resp.status_code, 404)
        self.assertContains(draft_resp, 'Page Not Found', status_code=404)

    def test_contact_form_validation_and_success_message(self):
        url = reverse('core:contact')
        # Invalid submission stays on 200 with field errors
        bad_resp = self.client.post(
            url,
            {
                'full_name': 'A',
                'email': 'not-an-email',
                'topic': 'general',
                'message': 'short',
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'Enter a valid email address.')

        # Valid submission redirects with confirmation toast message
        good_resp = self.client.post(
            url,
            {
                'full_name': 'Alex Morgan',
                'email': 'alex@example.com',
                'topic': 'enrollment',
                'message': 'Hello, I would like to learn more about courses.',
            },
            follow=True,
        )
        self.assertEqual(good_resp.status_code, 200)
        self.assertContains(good_resp, 'Thank you, Alex Morgan!')

    def test_contact_form_csrf_enforced(self):
        csrf_client = Client(enforce_csrf_checks=True)
        resp = csrf_client.post(
            reverse('core:contact'),
            {
                'full_name': 'Alex Morgan',
                'email': 'alex@example.com',
                'topic': 'general',
                'message': 'Testing CSRF protection explicitly.',
            },
        )
        self.assertEqual(resp.status_code, 403)

    def test_static_assets_discoverable(self):
        for rel_path in (
            'css/lumina.css',
            'js/lumina.js',
            'images/stitch/lumina_01_136757f2bc96.png',
            'images/stitch/lumina_02_dc88c4577b38.png',
            'images/stitch/lumina_08_e437114c5c3e.png',
            'images/stitch/lumina_15_a7f52e6da660.png',
        ):
            found = finders.find(rel_path)
            self.assertIsNotNone(found, f'Missing static asset: {rel_path}')

    def test_custom_404_page_renders(self):
        resp = self.client.get('/does-not-exist-xyz/')
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, 'Page Not Found', status_code=404)


class AdminPortalViewTests(TestCase):
    """Comprehensive Stage 7 tests for the Custom Admin Portal & RBAC protections."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='portal_admin',
            email='portal_admin@example.com',
            first_name='Ada',
            last_name='Admin',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.superuser = User.objects.create_superuser(
            username='portal_super',
            email='portal_super@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.instructor = User.objects.create_user(
            username='portal_inst',
            email='portal_inst@example.com',
            first_name='Grace',
            last_name='Hopper',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.other_instructor = User.objects.create_user(
            username='portal_inst2',
            email='portal_inst2@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.student = User.objects.create_user(
            username='portal_stu',
            email='portal_stu@example.com',
            first_name='Alan',
            last_name='Turing',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.used_cat = Category.objects.create(
            name='Computer Science', slug='computer-science'
        )
        self.unused_cat = Category.objects.create(
            name='Unused Topic', slug='unused-topic'
        )
        self.course1 = Course.objects.create(
            category=self.used_cat,
            instructor=self.instructor,
            course_code='CS-101',
            title='Algorithms 101',
            slug='algorithms-101',
            description='Core algorithms.',
            status=Course.Status.PUBLISHED,
        )
        self.course2 = Course.objects.create(
            category=self.used_cat,
            instructor=self.other_instructor,
            course_code='CS-202',
            title='Compilers Draft',
            slug='compilers-draft',
            description='Lexing and parsing.',
            status=Course.Status.DRAFT,
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course1,
            progress_percent=Decimal('75.00'),
        )
        self.quiz = Quiz.objects.create(
            course=self.course1,
            title='Big-O Quiz',
            pass_percent=Decimal('50.00'),
            max_attempts=2,
            is_published=True,
        )
        self.q1 = Question.objects.create(
            quiz=self.quiz, question_text='Binary search time?', points=Decimal('2.00'), order_index=1
        )
        self.q1_ok = QuestionOption.objects.create(
            question=self.q1, option_text='O(log n)', is_correct=True, order_index=1
        )
        attempt = start_quiz_attempt(self.quiz, self.student)
        record_quiz_response(attempt, self.student, self.q1, self.q1_ok)
        submit_quiz_attempt(attempt, self.student)

        self.assignment = Assignment.objects.create(
            course=self.course1,
            title='Sorting Report',
            instructions='Compare quicksort and mergesort.',
            max_marks=Decimal('40.00'),
            is_published=True,
        )
        self.submission = submit_assignment(
            self.assignment, self.student, submission_text='Submitted analysis.'
        )

    def _login(self, user):
        self.client.force_login(user)

    def test_admin_portal_rbac_blocks_non_admins(self):
        routes = [
            reverse('core:admin_dashboard'),
            reverse('admin_portal:user_list'),
            reverse('admin_portal:category_list'),
            reverse('admin_portal:course_list'),
            reverse('admin_portal:enrollment_list'),
            reverse('admin_portal:quiz_list'),
            reverse('admin_portal:assignment_list'),
            reverse('admin_portal:submission_list'),
        ]
        # Unauthenticated -> 302 login
        for url in routes:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302, f'Expected 302 for anon {url}')
            self.assertIn('/accounts/login/', resp['Location'])

        # Student & Instructor -> 403
        for user in (self.student, self.instructor):
            self._login(user)
            for url in routes:
                self.assertEqual(
                    self.client.get(url).status_code, 403, f'Expected 403 for {user.role} {url}'
                )

        # Admin -> 200
        self._login(self.admin)
        for url in routes:
            self.assertEqual(
                self.client.get(url).status_code, 200, f'Expected 200 for ADMIN {url}'
            )

    def test_admin_dashboard_metrics_and_animations(self):
        self._login(self.admin)
        resp = self.client.get(reverse('core:admin_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Welcome back, Ada.')
        self.assertContains(resp, 'data-counter="5"')  # 5 total users
        self.assertContains(resp, 'chart-bar-fill')
        self.assertContains(resp, 'data-bar-height=')
        self.assertContains(resp, 'CS-101')
        self.assertContains(resp, 'Alan Turing')

    def test_user_management_filters_and_privilege_guards(self):
        self._login(self.admin)
        # Filter by role
        resp = self.client.get(reverse('admin_portal:user_list'), {'role': 'STUDENT'})
        self.assertContains(resp, 'Alan Turing')
        self.assertNotContains(resp, 'Grace Hopper')

        # Non-superuser admin cannot edit or toggle superuser
        self.assertEqual(
            self.client.get(reverse('admin_portal:user_edit', args=[self.superuser.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('admin_portal:user_toggle_active', args=[self.superuser.pk])).status_code,
            403,
        )

        # Self-deactivation blocked
        resp_self = self.client.post(
            reverse('admin_portal:user_toggle_active', args=[self.admin.pk]),
            follow=True,
        )
        self.assertContains(resp_self, 'cannot deactivate your own admin account')
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

        # Self-demotion blocked
        resp_demote = self.client.post(
            reverse('admin_portal:user_edit', args=[self.admin.pk]),
            {
                'first_name': 'Ada',
                'last_name': 'Admin',
                'email': self.admin.email,
                'role': User.Role.STUDENT,
                'is_active': 'on',
            },
        )
        self.assertEqual(resp_demote.status_code, 200)
        self.assertContains(resp_demote, 'cannot remove your own ADMIN role')

        # Deactivating/reactivating a student works & spoofed is_superuser ignored
        self.client.post(
            reverse('admin_portal:user_edit', args=[self.student.pk]),
            {
                'first_name': 'Alan',
                'last_name': 'Turing',
                'email': self.student.email,
                'role': User.Role.STUDENT,
                'is_active': 'on',
                'is_superuser': 'on',  # ignored!
            },
        )
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_superuser)

        self.client.post(reverse('admin_portal:user_toggle_active', args=[self.student.pk]))
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_active)

    def test_category_crud_and_safe_delete_protection(self):
        self._login(self.admin)
        # Create with auto-slug
        resp = self.client.post(
            reverse('admin_portal:category_create'),
            {'name': 'Cloud Computing', 'slug': '', 'description': 'AWS & K8s', 'is_active': 'on'},
        )
        self.assertRedirects(resp, reverse('admin_portal:category_list'))
        cat = Category.objects.get(name='Cloud Computing')
        self.assertEqual(cat.slug, 'cloud-computing')

        # Edit
        self.client.post(
            reverse('admin_portal:category_edit', args=[cat.pk]),
            {'name': 'Cloud Systems', 'slug': 'cloud-systems', 'description': 'Updated', 'is_active': 'on'},
        )
        cat.refresh_from_db()
        self.assertEqual(cat.name, 'Cloud Systems')

        # Cannot delete category referenced by courses
        resp_prot = self.client.post(
            reverse('admin_portal:category_delete', args=[self.used_cat.pk]),
            follow=True,
        )
        self.assertContains(resp_prot, 'Cannot delete')
        self.assertTrue(Category.objects.filter(pk=self.used_cat.pk).exists())

        # Safe deletion of unused category succeeds
        self.client.post(reverse('admin_portal:category_delete', args=[self.unused_cat.pk]))
        self.assertFalse(Category.objects.filter(pk=self.unused_cat.pk).exists())

    def test_course_enrollment_and_assessment_oversight(self):
        self._login(self.admin)
        # Courses across BOTH instructors visible
        resp_c = self.client.get(reverse('admin_portal:course_list'))
        self.assertContains(resp_c, 'Algorithms 101')
        self.assertContains(resp_c, 'Compilers Draft')

        # Toggle course status Draft -> Published
        self.client.post(reverse('admin_portal:course_toggle_status', args=[self.course2.pk]))
        self.course2.refresh_from_db()
        self.assertEqual(self.course2.status, Course.Status.PUBLISHED)

        # Enrollments list & detail
        resp_e = self.client.get(reverse('admin_portal:enrollment_list'))
        self.assertContains(resp_e, 'Alan Turing')
        resp_ed = self.client.get(reverse('admin_portal:enrollment_detail', args=[self.enrollment.pk]))
        self.assertContains(resp_ed, '75%')
        self.assertContains(resp_ed, 'Big-O Quiz')

        # Quizzes, Assignments & Submissions oversight
        resp_q = self.client.get(reverse('admin_portal:quiz_detail', args=[self.quiz.pk]))
        self.assertContains(resp_q, 'Pass rate 100.0%')
        resp_a = self.client.get(reverse('admin_portal:assignment_list'))
        self.assertContains(resp_a, 'Sorting Report')
        resp_s = self.client.get(reverse('admin_portal:submission_list'))
        self.assertContains(resp_s, reverse('instructor:submission_grade', args=[self.submission.pk]))

    def test_last_active_admin_protection(self):
        # Demote self.admin using superuser, then verify last active admin cannot be deactivated/demoted
        self.admin.is_active = False
        self.admin.save(update_fields=['is_active'])
        self._login(self.superuser)
        resp = self.client.post(
            reverse('admin_portal:user_edit', args=[self.superuser.pk]),
            {
                'first_name': '',
                'last_name': '',
                'email': self.superuser.email,
                'role': User.Role.STUDENT,
                'is_active': 'on',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.superuser.refresh_from_db()
        self.assertEqual(self.superuser.role, User.Role.ADMIN)

    def test_stage7_post_only_and_csrf_enforced(self):
        self._login(self.admin)
        # GET rejected with 405 on state-changing endpoints
        self.assertEqual(
            self.client.get(reverse('admin_portal:user_toggle_active', args=[self.student.pk])).status_code,
            405,
        )
        self.assertEqual(
            self.client.get(reverse('admin_portal:category_delete', args=[self.unused_cat.pk])).status_code,
            405,
        )
        self.assertEqual(
            self.client.get(reverse('admin_portal:course_toggle_status', args=[self.course1.pk])).status_code,
            405,
        )

        # CSRF strictly enforced
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)
        self.assertEqual(
            csrf_client.post(reverse('admin_portal:user_toggle_active', args=[self.student.pk])).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(reverse('admin_portal:category_delete', args=[self.unused_cat.pk])).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(reverse('admin_portal:course_toggle_status', args=[self.course1.pk])).status_code,
            403,
        )
