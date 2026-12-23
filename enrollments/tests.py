from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse

from courses.models import Category, Course, Lesson, Module

from .models import Enrollment, LessonProgress
from .services import recalculate_progress, set_lesson_completion

User = get_user_model()


class EnrollmentsAndProgressTests(TestCase):
    """Unit tests for Enrollment, LessonProgress, and centralized progress service."""

    def setUp(self):
        self.instructor = User.objects.create_user(
            username='enr_instructor',
            email='enr_instructor@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.admin = User.objects.create_user(
            username='enr_admin',
            email='enr_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.student = User.objects.create_user(
            username='enr_student',
            email='enr_student@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.category = Category.objects.create(
            name='Data Science',
            slug='data-science',
        )
        self.course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='DS-101',
            title='Data Analysis Basics',
            slug='data-analysis-basics',
            description='Learn SQL, Pandas, and NumPy fundamentals.',
            status=Course.Status.PUBLISHED,
        )
        self.other_course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='DS-201',
            title='Empty Advanced Course',
            slug='empty-advanced-course',
            description='Course with no lessons yet.',
            status=Course.Status.PUBLISHED,
        )
        self.module = Module.objects.create(
            course=self.course,
            title='Week 1',
            order_index=1,
        )
        self.other_module = Module.objects.create(
            course=self.other_course,
            title='Other Week 1',
            order_index=1,
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module,
            title='Intro',
            content='Welcome.',
            order_index=1,
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module,
            title='DataFrames',
            content='Pandas basics.',
            order_index=2,
        )
        self.lesson3 = Lesson.objects.create(
            module=self.module,
            title='Arrays',
            content='NumPy basics.',
            order_index=3,
        )
        # Unpublished lesson should NOT affect progress denominator
        self.draft_lesson = Lesson.objects.create(
            module=self.module,
            title='Draft Extra',
            content='Not published yet.',
            order_index=4,
            is_published=False,
        )
        self.other_lesson = Lesson.objects.create(
            module=self.other_module,
            title='Outside Lesson',
            content='Belongs to another course.',
            order_index=1,
        )

    def test_successful_student_enrollment_defaults_and_custom_user_fk(self):
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
        )
        enrollment.full_clean()
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)
        self.assertEqual(enrollment.progress_percent, Decimal('0.00'))
        self.assertIsNotNone(enrollment.enrolled_at)
        self.assertIsNone(enrollment.completed_at)
        self.assertIsNotNone(enrollment.updated_at)
        self.assertEqual(
            Enrollment._meta.get_field('student').remote_field.model,
            User,
        )
        self.assertEqual(settings.AUTH_USER_MODEL, 'accounts.User')
        self.assertIn('enr_student', str(enrollment))

        with self.assertRaises(ProtectedError):
            self.student.delete()
        with self.assertRaises(ProtectedError):
            self.course.delete()

    def test_reject_non_student_enrollment(self):
        for non_student in (self.instructor, self.admin):
            bad_enrollment = Enrollment(student=non_student, course=self.course)
            with self.assertRaises(ValidationError) as ctx:
                bad_enrollment.full_clean()
            self.assertIn('student', ctx.exception.message_dict)

    def test_duplicate_enrollment_prevented(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(student=self.student, course=self.course)

    def test_enrollment_invalid_status_validation(self):
        bad = Enrollment(
            student=self.student,
            course=self.course,
            status='INVALID_STATUS',
        )
        with self.assertRaises(ValidationError) as ctx:
            bad.full_clean()
        self.assertIn('status', ctx.exception.message_dict)

    def test_lesson_progress_creation_and_duplicate_prevention(self):
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
        )
        lp = LessonProgress.objects.create(
            enrollment=enrollment,
            lesson=self.lesson1,
            is_completed=False,
        )
        lp.full_clean()
        self.assertFalse(lp.is_completed)
        self.assertIsNone(lp.completed_at)
        self.assertIsNotNone(lp.last_accessed_at)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                LessonProgress.objects.create(
                    enrollment=enrollment,
                    lesson=self.lesson1,
                )

    def test_cross_course_lesson_progress_blocked_model_and_service(self):
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
        )
        bad_progress = LessonProgress(
            enrollment=enrollment,
            lesson=self.other_lesson,
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_progress.full_clean()
        self.assertIn('lesson', ctx.exception.message_dict)

        with self.assertRaises(ValidationError) as ctx2:
            set_lesson_completion(enrollment, self.other_lesson, True)
        self.assertIn('lesson', ctx2.exception.message_dict)

    def test_zero_lesson_course_progress_is_safe(self):
        empty_course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='DS-000',
            title='Zero Lesson Course',
            slug='zero-lesson-course',
            description='No lessons created yet.',
        )
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=empty_course,
        )
        result = recalculate_progress(enrollment)
        enrollment.refresh_from_db()
        self.assertEqual(result, Decimal('0.00'))
        self.assertEqual(enrollment.progress_percent, Decimal('0.00'))
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)

    def test_progress_calculation_rounding_complete_and_reopen(self):
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
        )

        # Complete 1 of 3 published lessons => 33.33%
        p1 = set_lesson_completion(enrollment, self.lesson1, True)
        enrollment.refresh_from_db()
        self.assertTrue(p1.is_completed)
        self.assertIsNotNone(p1.completed_at)
        self.assertEqual(enrollment.progress_percent, Decimal('33.33'))
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)

        # Complete 2 of 3 published lessons => 66.67% (ROUND_HALF_UP)
        set_lesson_completion(enrollment, self.lesson2, True)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, Decimal('66.67'))
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)

        # Complete draft lesson => progress stays 66.67% (unpublished ignored)
        set_lesson_completion(enrollment, self.draft_lesson, True)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, Decimal('66.67'))

        # Complete 3 of 3 published lessons => 100.00% and status COMPLETED
        set_lesson_completion(enrollment, self.lesson3, True)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, Decimal('100.00'))
        self.assertEqual(enrollment.status, Enrollment.Status.COMPLETED)
        self.assertIsNotNone(enrollment.completed_at)

        # Reopen lesson 2 => 66.67% and status back to ACTIVE, completed_at cleared
        p2 = set_lesson_completion(enrollment, self.lesson2, False)
        enrollment.refresh_from_db()
        self.assertFalse(p2.is_completed)
        self.assertIsNone(p2.completed_at)
        self.assertEqual(enrollment.progress_percent, Decimal('66.67'))
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)
        self.assertIsNone(enrollment.completed_at)

    def test_dropped_enrollment_status_preserved_on_recalculate(self):
        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.DROPPED,
        )
        set_lesson_completion(enrollment, self.lesson1, True)
        set_lesson_completion(enrollment, self.lesson2, True)
        set_lesson_completion(enrollment, self.lesson3, True)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, Decimal('100.00'))
        self.assertEqual(enrollment.status, Enrollment.Status.DROPPED)


class StudentPortalViewTests(TestCase):
    """Stage 4 end-to-end tests for Student Dashboard, My Courses, Enroll, and Lesson Player."""

    def setUp(self):
        self.instructor = User.objects.create_user(
            username='sp_instructor',
            email='sp_instructor@example.com',
            first_name='Elena',
            last_name='Rostova',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.admin = User.objects.create_user(
            username='sp_admin',
            email='sp_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.student = User.objects.create_user(
            username='sp_student',
            email='sp_student@example.com',
            first_name='Alex',
            last_name='Morgan',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username='sp_other',
            email='sp_other@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.category = Category.objects.create(name='Systems', slug='systems')
        self.course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='SYS-101',
            title='Cloud Architecture',
            slug='cloud-architecture',
            description='Learn scalable cloud engineering.',
            status=Course.Status.PUBLISHED,
        )
        self.rec_course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='SYS-202',
            title='Kubernetes Essentials',
            slug='kubernetes-essentials',
            description='Container orchestration basics.',
            status=Course.Status.PUBLISHED,
        )
        self.draft_course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='SYS-999',
            title='Hidden Draft',
            slug='hidden-draft',
            description='Not published.',
            status=Course.Status.DRAFT,
        )
        self.mod = Module.objects.create(
            course=self.course, title='Foundations', order_index=1
        )
        self.l1 = Lesson.objects.create(
            module=self.mod,
            title='Lesson One',
            content='Intro content.',
            duration_minutes=15,
            order_index=1,
        )
        self.l2 = Lesson.objects.create(
            module=self.mod,
            title='Lesson Two',
            lesson_type=Lesson.LessonType.VIDEO_LINK,
            video_url='https://example.com/video/2',
            content='Video summary notes.',
            duration_minutes=20,
            order_index=2,
        )

    def test_student_dashboard_empty_state_and_permissions(self):
        # Unauthenticated redirects
        self.assertEqual(
            self.client.get(reverse('core:student_dashboard')).status_code, 302
        )
        # Non-students forbidden
        for user in (self.instructor, self.admin):
            self.client.force_login(user)
            self.assertEqual(
                self.client.get(reverse('core:student_dashboard')).status_code, 403
            )
            self.assertEqual(
                self.client.get(reverse('enrollments:my_courses')).status_code, 403
            )

        # Student with 0 enrollments sees clean empty state & recommended courses
        self.client.force_login(self.student)
        resp = self.client.get(reverse('core:student_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Welcome back, Alex!')
        self.assertContains(resp, 'No Enrolled Courses Yet')
        self.assertContains(resp, 'Cloud Architecture')  # Recommended
        self.assertNotContains(resp, 'Hidden Draft')
        self.assertContains(resp, 'data-counter="0"')

    def test_enrollment_flow_duplicate_block_and_draft_404(self):
        self.client.force_login(self.student)

        # Draft course enrollment blocked (404)
        self.assertEqual(
            self.client.post(
                reverse('enrollments:enroll', args=[self.draft_course.slug])
            ).status_code,
            404,
        )

        # Enroll in published course
        resp = self.client.post(
            reverse('enrollments:enroll', args=[self.course.slug]), follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Successfully enrolled in Cloud Architecture!')
        self.assertEqual(
            Enrollment.objects.filter(student=self.student, course=self.course).count(),
            1,
        )

        # Duplicate enroll does NOT create second row
        dup_resp = self.client.post(
            reverse('enrollments:enroll', args=[self.course.slug]), follow=True
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'already enrolled')
        self.assertEqual(
            Enrollment.objects.filter(student=self.student, course=self.course).count(),
            1,
        )

    def test_my_courses_privacy_search_and_status_filter(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        Enrollment.objects.create(
            student=self.other_student, course=self.rec_course
        )

        self.client.force_login(self.student)
        url = reverse('enrollments:my_courses')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Cloud Architecture')
        self.assertNotContains(resp, 'Kubernetes Essentials')  # Other student's course

        # Filter by COMPLETED -> empty
        comp_resp = self.client.get(url, {'status': 'COMPLETED'})
        self.assertContains(comp_resp, 'No Matching Enrollments')

        # Search match
        self.assertContains(
            self.client.get(url, {'q': 'SYS-101'}), 'Cloud Architecture'
        )

    def test_lesson_player_access_control_navigation_and_completion(self):
        # Non-enrolled student blocked (403)
        self.client.force_login(self.student)
        self.assertEqual(
            self.client.get(
                reverse('enrollments:lesson_player', args=[self.course.slug])
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse('enrollments:toggle_lesson', args=[self.l1.pk])
            ).status_code,
            403,
        )

        # Enroll and open lesson 1
        enr = Enrollment.objects.create(student=self.student, course=self.course)
        r1 = self.client.get(
            reverse('enrollments:lesson_player', args=[self.course.slug])
        )
        self.assertEqual(r1.status_code, 200)
        self.assertContains(r1, 'Lesson One')
        self.assertContains(
            r1,
            reverse(
                'enrollments:lesson_player_lesson', args=[self.course.slug, self.l2.pk]
            ),
        )

        # Mark lesson 1 complete => 50.00%
        t1 = self.client.post(
            reverse('enrollments:toggle_lesson', args=[self.l1.pk]),
            {'action': 'complete'},
            follow=True,
        )
        self.assertEqual(t1.status_code, 200)
        enr.refresh_from_db()
        self.assertEqual(enr.progress_percent, Decimal('50.00'))
        self.assertEqual(enr.status, Enrollment.Status.ACTIVE)
        self.assertContains(t1, 'lumina-complete-pulse')

        # Mark lesson 2 complete => 100.00% COMPLETED
        t2 = self.client.post(
            reverse('enrollments:toggle_lesson', args=[self.l2.pk]),
            {'action': 'complete'},
            follow=True,
        )
        self.assertEqual(t2.status_code, 200)
        enr.refresh_from_db()
        self.assertEqual(enr.progress_percent, Decimal('100.00'))
        self.assertEqual(enr.status, Enrollment.Status.COMPLETED)
        self.assertContains(t2, 'https://example.com/video/2')

        # Reopen lesson 1 => 50.00% ACTIVE
        self.client.post(
            reverse('enrollments:toggle_lesson', args=[self.l1.pk]),
            {'action': 'incomplete'},
        )
        enr.refresh_from_db()
        self.assertEqual(enr.progress_percent, Decimal('50.00'))
        self.assertEqual(enr.status, Enrollment.Status.ACTIVE)

    def test_enroll_and_toggle_csrf_enforced(self):
        csrf_client = Client(enforce_csrf_checks=True)
        self.assertEqual(
            csrf_client.post(
                reverse('enrollments:enroll', args=[self.course.slug])
            ).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(
                reverse('enrollments:toggle_lesson', args=[self.l1.pk])
            ).status_code,
            403,
        )
