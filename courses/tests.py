from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from assessments.models import Assignment, Question, QuestionOption, Quiz, Submission
from assessments.services import submit_assignment
from enrollments.models import Enrollment

from .models import Category, Course, Lesson, Module

User = get_user_model()


class CoursesModelTests(TestCase):
    """Unit tests for Category, Course, Module, and Lesson models."""

    def setUp(self):
        self.instructor = User.objects.create_user(
            username='prof_python',
            email='prof_python@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.admin = User.objects.create_user(
            username='lms_admin',
            email='lms_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.student = User.objects.create_user(
            username='learner_one',
            email='learner1@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.category = Category.objects.create(
            name='Programming',
            slug='programming',
            description='Software development and coding courses.',
        )
        self.course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='PY-101',
            title='Python Foundations',
            slug='python-foundations',
            description='Learn Python syntax, data structures, and scripting.',
            duration_hours=Decimal('12.50'),
        )

    def test_category_creation_and_unique_name_slug(self):
        self.assertEqual(str(self.category), 'Programming')
        self.assertTrue(self.category.is_active)
        self.assertIsNotNone(self.category.created_at)
        self.assertIsNotNone(self.category.updated_at)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Category.objects.create(name='Programming', slug='programming-2')

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Category.objects.create(name='Programming 2', slug='programming')

    def test_course_creation_defaults_and_custom_user_fk(self):
        self.assertEqual(self.course.level, Course.Level.BEGINNER)
        self.assertEqual(self.course.status, Course.Status.DRAFT)
        self.assertEqual(self.course.instructor, self.instructor)
        self.assertIn(self.course, self.instructor.courses_taught.all())
        self.assertEqual(
            Course._meta.get_field('instructor').remote_field.model,
            User,
        )
        self.assertEqual(settings.AUTH_USER_MODEL, 'accounts.User')
        self.assertEqual(str(self.course), 'PY-101 - Python Foundations')
        self.assertIsNotNone(self.course.created_at)
        self.assertIsNotNone(self.course.updated_at)

    def test_course_rejects_student_as_instructor(self):
        bad_course = Course(
            category=self.category,
            instructor=self.student,
            course_code='BAD-101',
            title='Invalid Course',
            slug='invalid-course',
            description='Should fail role check.',
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_course.full_clean()
        self.assertIn('instructor', ctx.exception.message_dict)

    def test_course_allows_admin_as_instructor_and_validates_choices(self):
        admin_course = Course(
            category=self.category,
            instructor=self.admin,
            course_code='ADM-101',
            title='LMS Orientation',
            slug='lms-orientation',
            description='Platform guide.',
            level=Course.Level.INTERMEDIATE,
            status=Course.Status.PUBLISHED,
        )
        admin_course.full_clean()
        admin_course.save()
        self.assertEqual(admin_course.status, Course.Status.PUBLISHED)

        invalid_choice_course = Course(
            category=self.category,
            instructor=self.instructor,
            course_code='LVL-999',
            title='Bad Level',
            slug='bad-level',
            description='Invalid choice test.',
            level='EXPERT',
            status='UNKNOWN',
        )
        with self.assertRaises(ValidationError) as ctx:
            invalid_choice_course.full_clean()
        self.assertIn('level', ctx.exception.message_dict)
        self.assertIn('status', ctx.exception.message_dict)

    def test_course_protect_prevents_deleting_used_category_or_instructor(self):
        with self.assertRaises(ProtectedError):
            self.category.delete()
        with self.assertRaises(ProtectedError):
            self.instructor.delete()

    def test_module_ordering_and_unique_order_per_course(self):
        m2 = Module.objects.create(
            course=self.course,
            title='Functions & Modules',
            order_index=2,
        )
        m1 = Module.objects.create(
            course=self.course,
            title='Getting Started',
            order_index=1,
        )
        ordered = list(self.course.modules.all())
        self.assertEqual(ordered, [m1, m2])
        self.assertIsNotNone(m1.created_at)
        self.assertIsNotNone(m1.updated_at)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Module.objects.create(
                    course=self.course,
                    title='Duplicate Order',
                    order_index=1,
                )

    def test_lesson_ordering_unique_order_and_type_validation(self):
        module = Module.objects.create(
            course=self.course,
            title='Intro Module',
            order_index=1,
        )
        l2 = Lesson.objects.create(
            module=module,
            title='Variables Video',
            lesson_type=Lesson.LessonType.VIDEO_LINK,
            video_url='https://example.com/videos/variables',
            order_index=2,
        )
        l1 = Lesson.objects.create(
            module=module,
            title='Welcome Text',
            lesson_type=Lesson.LessonType.TEXT,
            content='Welcome to Python Foundations.',
            order_index=1,
        )
        self.assertEqual(list(module.lessons.all()), [l1, l2])
        self.assertIsNotNone(l1.created_at)
        self.assertIsNotNone(l1.updated_at)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Lesson.objects.create(
                    module=module,
                    title='Duplicate Lesson Order',
                    lesson_type=Lesson.LessonType.TEXT,
                    content='Duplicate.',
                    order_index=1,
                )

        # VIDEO_LINK requires video_url
        bad_video = Lesson(
            module=module,
            title='Missing Video URL',
            lesson_type=Lesson.LessonType.VIDEO_LINK,
            order_index=3,
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_video.full_clean()
        self.assertIn('video_url', ctx.exception.message_dict)

        # DOCUMENT requires attachment_path
        bad_doc = Lesson(
            module=module,
            title='Missing Attachment',
            lesson_type=Lesson.LessonType.DOCUMENT,
            order_index=4,
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_doc.full_clean()
        self.assertIn('attachment_path', ctx.exception.message_dict)


class InstructorPortalViewTests(TestCase):
    """Comprehensive Stage 6 tests for the Instructor Studio & cross-instructor RBAC."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='inst_admin',
            email='inst_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.instructor = User.objects.create_user(
            username='lead_inst',
            email='lead_inst@example.com',
            first_name='Elena',
            last_name='Rostova',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.other_instructor = User.objects.create_user(
            username='other_inst',
            email='other_inst@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.student = User.objects.create_user(
            username='enrolled_stu',
            email='enrolled_stu@example.com',
            first_name='Alex',
            last_name='Morgan',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username='other_stu',
            email='other_stu@example.com',
            first_name='Secret',
            last_name='Learner',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.category = Category.objects.create(
            name='Engineering', slug='engineering'
        )
        self.course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='CS-301',
            title='Distributed Systems',
            slug='distributed-systems',
            description='Consensus, sharding, and fault tolerance.',
            status=Course.Status.PUBLISHED,
        )
        self.other_course = Course.objects.create(
            category=self.category,
            instructor=self.other_instructor,
            course_code='CS-401',
            title='Private Quantum Course',
            slug='private-quantum',
            description='Owned by another instructor.',
            status=Course.Status.PUBLISHED,
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            progress_percent=Decimal('65.00'),
        )
        self.other_enrollment = Enrollment.objects.create(
            student=self.other_student,
            course=self.other_course,
            progress_percent=Decimal('20.00'),
        )
        self.module1 = Module.objects.create(
            course=self.course, title='Module One', order_index=1
        )
        self.module2 = Module.objects.create(
            course=self.course, title='Module Two', order_index=2
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module1,
            title='Intro Text',
            lesson_type=Lesson.LessonType.TEXT,
            content='Hello world.',
            order_index=1,
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module1,
            title='Deep Dive',
            lesson_type=Lesson.LessonType.TEXT,
            content='Deeper content.',
            order_index=2,
        )
        self.other_module = Module.objects.create(
            course=self.other_course, title='Other Mod', order_index=1
        )
        self.other_lesson = Lesson.objects.create(
            module=self.other_module,
            title='Other Lesson',
            lesson_type=Lesson.LessonType.TEXT,
            content='Hidden.',
            order_index=1,
        )
        self.assignment = Assignment.objects.create(
            course=self.course,
            module=self.module1,
            title='Event Queue Lab',
            instructions='Design an idempotent queue.',
            max_marks=Decimal('100.00'),
            due_date=timezone.now() + timedelta(days=5),
            is_published=True,
        )
        self.other_assignment = Assignment.objects.create(
            course=self.other_course,
            title='Quantum Lab',
            instructions='Confidential.',
            max_marks=Decimal('50.00'),
            is_published=True,
        )
        self.submission = submit_assignment(
            self.assignment,
            self.student,
            submission_text='My queue implementation notes.',
            file_path='https://example.com/queue-lab',
        )
        self.other_submission = submit_assignment(
            self.other_assignment,
            self.other_student,
            submission_text='Quantum solution.',
        )

    def _login(self, user):
        self.client.force_login(user)

    def test_dashboard_metrics_animations_empty_state_and_rbac(self):
        # Unauthenticated redirects to login
        self.assertEqual(
            self.client.get(reverse('core:instructor_dashboard')).status_code, 302
        )
        # Student gets 403
        self._login(self.student)
        self.assertEqual(
            self.client.get(reverse('core:instructor_dashboard')).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse('instructor:course_list')).status_code, 403
        )

        # Instructor sees live metrics, Stitch chart hooks, and ONLY own data
        self._login(self.instructor)
        resp = self.client.get(reverse('core:instructor_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Welcome back, Elena!')
        self.assertContains(resp, 'Distributed Systems')
        self.assertContains(resp, 'Event Queue Lab')
        self.assertContains(resp, 'chart-bar-fill')
        self.assertContains(resp, 'data-bar-height="65.0"')
        self.assertNotContains(resp, 'Private Quantum Course')
        self.assertNotContains(resp, 'Quantum Lab')

        # Fresh instructor with 0 courses sees clean empty states
        new_inst = User.objects.create_user(
            username='brand_new_inst',
            email='new_inst@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self._login(new_inst)
        resp_empty = self.client.get(reverse('core:instructor_dashboard'))
        self.assertEqual(resp_empty.status_code, 200)
        self.assertContains(resp_empty, 'No submissions are currently waiting')

    def test_course_crud_server_ownership_and_cross_instructor_isolation(self):
        self._login(self.instructor)
        # Create course attempting to spoof instructor=<other_instructor.pk>
        resp = self.client.post(
            reverse('instructor:course_create'),
            {
                'category': self.category.pk,
                'course_code': 'PY-900',
                'title': 'Async Python Mastery',
                'slug': '',
                'description': 'Production asyncio patterns.',
                'level': Course.Level.ADVANCED,
                'status': Course.Status.DRAFT,
                'duration_hours': '12.5',
                'thumbnail_path': '',
                'instructor': self.other_instructor.pk,  # spoof attempt!
            },
        )
        created = Course.objects.get(course_code='PY-900')
        self.assertRedirects(
            resp, reverse('instructor:course_detail', args=[created.pk])
        )
        # Ownership MUST stay locked to request.user
        self.assertEqual(created.instructor, self.instructor)
        self.assertEqual(created.status, Course.Status.DRAFT)

        # Toggle Draft -> Published
        self.client.post(
            reverse('instructor:course_toggle_status', args=[created.pk])
        )
        created.refresh_from_db()
        self.assertEqual(created.status, Course.Status.PUBLISHED)

        # Edit preserves ownership
        self.client.post(
            reverse('instructor:course_edit', args=[created.pk]),
            {
                'category': self.category.pk,
                'course_code': 'PY-900',
                'title': 'Async Python Pro',
                'slug': created.slug,
                'description': 'Updated description.',
                'level': Course.Level.ADVANCED,
                'status': Course.Status.PUBLISHED,
                'duration_hours': '14.0',
                'thumbnail_path': '',
                'instructor': self.other_instructor.pk,
            },
        )
        created.refresh_from_db()
        self.assertEqual(created.title, 'Async Python Pro')
        self.assertEqual(created.instructor, self.instructor)

        # Course list hides other instructor's course
        resp_list = self.client.get(reverse('instructor:course_list'))
        self.assertContains(resp_list, 'Async Python Pro')
        self.assertNotContains(resp_list, 'Private Quantum Course')

        # Cross-instructor access strictly blocked (403)
        self.assertEqual(
            self.client.get(reverse('instructor:course_detail', args=[self.other_course.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse('instructor:course_edit', args=[self.other_course.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('instructor:course_toggle_status', args=[self.other_course.pk])).status_code,
            403,
        )

    def test_module_and_lesson_crud_reordering_and_ownership(self):
        self._login(self.instructor)

        # Cross-instructor module & lesson edits blocked
        self.assertEqual(
            self.client.get(reverse('instructor:module_create', args=[self.other_course.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse('instructor:module_edit', args=[self.other_module.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('instructor:module_delete', args=[self.other_module.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse('instructor:lesson_edit', args=[self.other_lesson.pk])).status_code,
            403,
        )

        # Reorder module2 UP safely (no unique constraint IntegrityError)
        self.client.post(
            reverse('instructor:module_move', args=[self.module2.pk]),
            {'direction': 'up'},
        )
        self.module1.refresh_from_db()
        self.module2.refresh_from_db()
        self.assertEqual(self.module2.order_index, 1)
        self.assertEqual(self.module1.order_index, 2)

        # Reorder lesson1 DOWN safely
        self.client.post(
            reverse('instructor:lesson_move', args=[self.lesson1.pk]),
            {'direction': 'down'},
        )
        self.lesson1.refresh_from_db()
        self.lesson2.refresh_from_db()
        self.assertEqual(self.lesson2.order_index, 1)
        self.assertEqual(self.lesson1.order_index, 2)

        # Toggle lesson publish
        self.client.post(
            reverse('instructor:lesson_toggle_publish', args=[self.lesson1.pk])
        )
        self.lesson1.refresh_from_db()
        self.assertFalse(self.lesson1.is_published)

        # Invalid VIDEO_LINK lesson without video_url rejected cleanly
        resp_bad = self.client.post(
            reverse('instructor:lesson_create', args=[self.module1.pk]),
            {
                'title': 'Broken Video',
                'lesson_type': Lesson.LessonType.VIDEO_LINK,
                'content': '',
                'video_url': '',
                'attachment_path': '',
                'duration_minutes': '5',
                'order_index': '3',
                'is_published': 'on',
            },
        )
        self.assertEqual(resp_bad.status_code, 200)
        self.assertContains(resp_bad, 'Video URL is required')

    def test_student_roster_and_progress_privacy(self):
        self._login(self.instructor)
        resp = self.client.get(reverse('instructor:student_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Alex Morgan')
        self.assertNotContains(resp, 'Secret Learner')

        # Filtering by another instructor's course returns 403
        self.assertEqual(
            self.client.get(
                reverse('instructor:student_list'),
                {'course': self.other_course.pk},
            ).status_code,
            403,
        )
        # Viewing unrelated student's enrollment returns 403
        self.assertEqual(
            self.client.get(
                reverse('instructor:student_detail', args=[self.other_enrollment.pk])
            ).status_code,
            403,
        )
        # Viewing own enrolled student succeeds
        resp_detail = self.client.get(
            reverse('instructor:student_detail', args=[self.enrollment.pk])
        )
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, 'Alex Morgan')
        self.assertContains(resp_detail, 'Event Queue Lab')

    def test_quiz_question_mcq_crud_and_student_answer_privacy(self):
        self._login(self.instructor)
        # Create quiz
        resp = self.client.post(
            reverse('instructor:quiz_create'),
            {
                'course': self.course.pk,
                'module': self.module1.pk,
                'title': 'Consensus MCQ',
                'instructions': 'Single choice.',
                'pass_percent': '60.00',
                'max_attempts': '2',
                'time_limit_minutes': '10',
                'weight_percent': '10.00',
                'is_published': 'on',
            },
        )
        quiz = Quiz.objects.get(title='Consensus MCQ')
        self.assertRedirects(
            resp, reverse('instructor:quiz_detail', args=[quiz.pk])
        )

        # Invalid MCQ: selecting an empty option as correct is rejected
        resp_bad_q = self.client.post(
            reverse('instructor:question_create', args=[quiz.pk]),
            {
                'question_text': 'Pick Raft?',
                'points': '2.00',
                'order_index': '1',
                'option_1': 'Raft',
                'option_2': 'Paxos',
                'option_3': '',
                'option_4': '',
                'correct_option': '3',
            },
        )
        self.assertEqual(resp_bad_q.status_code, 200)
        self.assertContains(resp_bad_q, 'cannot be an empty option')

        # Valid MCQ creation
        self.client.post(
            reverse('instructor:question_create', args=[quiz.pk]),
            {
                'question_text': 'Which protocol elects a leader?',
                'points': '2.00',
                'order_index': '1',
                'option_1': 'Raft',
                'option_2': 'SMTP',
                'option_3': 'DNS',
                'option_4': '',
                'correct_option': '1',
            },
        )
        q = Question.objects.get(quiz=quiz)
        self.assertEqual(q.options.count(), 3)
        self.assertEqual(q.options.filter(is_correct=True).count(), 1)

        # Edit MCQ & switch correct answer safely
        self.client.post(
            reverse('instructor:question_edit', args=[q.pk]),
            {
                'question_text': 'Updated leader protocol?',
                'points': '3.00',
                'order_index': '1',
                'option_1': 'HTTP',
                'option_2': 'Raft',
                'option_3': '',
                'option_4': '',
                'correct_option': '2',
            },
        )
        q.refresh_from_db()
        self.assertEqual(q.options.count(), 2)
        self.assertEqual(
            q.options.get(is_correct=True).option_text, 'Raft'
        )

        # Cross-instructor access blocked
        self._login(self.other_instructor)
        self.assertEqual(
            self.client.get(reverse('instructor:quiz_detail', args=[quiz.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('instructor:question_delete', args=[q.pk])).status_code,
            403,
        )

        # Student taking the quiz MUST NOT see is_correct flag!
        self._login(self.student)
        self.client.post(reverse('assessments:quiz_start', args=[quiz.pk]))
        att = quiz.attempts.get(student=self.student)
        resp_take = self.client.get(reverse('assessments:quiz_take', args=[att.pk]))
        self.assertEqual(resp_take.status_code, 200)
        self.assertNotContains(resp_take, 'is_correct')

    def test_assignment_crud_grading_and_cross_instructor_guards(self):
        self._login(self.instructor)
        # Submission queue hides other instructor's submission
        resp_q = self.client.get(reverse('instructor:submission_list'))
        self.assertContains(resp_q, 'Event Queue Lab')
        self.assertNotContains(resp_q, 'Quantum Lab')

        # Cross-instructor grading returns 403
        self.assertEqual(
            self.client.get(
                reverse('instructor:submission_grade', args=[self.other_submission.pk])
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse('instructor:submission_grade', args=[self.other_submission.pk]),
                {'marks_obtained': '10', 'status': 'GRADED', 'feedback': 'Sneak'},
            ).status_code,
            403,
        )

        # Out-of-range marks rejected
        resp_bad = self.client.post(
            reverse('instructor:submission_grade', args=[self.submission.pk]),
            {'marks_obtained': '150.00', 'status': 'GRADED', 'feedback': 'Too high'},
        )
        self.assertEqual(resp_bad.status_code, 200)
        self.assertContains(resp_bad, 'cannot exceed maximum marks')

        # Valid grading delegates to assessments.services.grade_submission
        resp_ok = self.client.post(
            reverse('instructor:submission_grade', args=[self.submission.pk]),
            {
                'marks_obtained': '92.50',
                'status': Submission.Status.GRADED,
                'feedback': 'Clean idempotency keys.',
            },
            follow=True,
        )
        self.assertContains(resp_ok, 'Saved grade for Alex Morgan')
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, Submission.Status.GRADED)
        self.assertEqual(self.submission.marks_obtained, Decimal('92.50'))
        self.assertEqual(self.submission.graded_by, self.instructor)

    def test_stage6_post_endpoints_enforce_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.instructor)

        self.assertEqual(
            csrf_client.post(
                reverse('instructor:course_toggle_status', args=[self.course.pk])
            ).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(
                reverse('instructor:module_move', args=[self.module1.pk]),
                {'direction': 'down'},
            ).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(
                reverse('instructor:submission_grade', args=[self.submission.pk]),
                {'marks_obtained': '80', 'status': 'GRADED'},
            ).status_code,
            403,
        )
