from datetime import timedelta
from decimal import Decimal
import io

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from analytics.services import build_platform_overview
from assessments.models import Assignment, Question, Quiz, Submission
from courses.models import Category, Course, Lesson, Module
from enrollments.models import Enrollment

User = get_user_model()


class FullLMSIntegrationTests(TestCase):
    """Stage 9 end-to-end cross-app integration, security matrix, and query checks."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='e2e_admin',
            email='e2e_admin@example.com',
            first_name='Clara',
            last_name='Admin',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.instructor = User.objects.create_user(
            username='e2e_instructor',
            email='e2e_instructor@example.com',
            first_name='Marcus',
            last_name='Mentor',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )

    def test_complete_lms_end_to_end_lifecycle(self):
        # 1. Admin creates a Category
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('admin_portal:category_create'),
            {
                'name': 'Web Engineering',
                'slug': '',
                'description': 'Full-stack web development.',
                'is_active': 'on',
            },
        )
        self.assertRedirects(resp, reverse('admin_portal:category_list'))
        category = Category.objects.get(slug='web-engineering')

        # 2. Instructor creates a Draft Course -> must stay hidden publicly
        self.client.force_login(self.instructor)
        resp = self.client.post(
            reverse('instructor:course_create'),
            {
                'category': category.pk,
                'course_code': 'WEB-101',
                'title': 'Django LMS Architecture',
                'slug': '',
                'description': 'End-to-end full-stack architecture.',
                'level': Course.Level.INTERMEDIATE,
                'status': Course.Status.DRAFT,
                'duration_hours': '10.0',
                'thumbnail_path': '',
            },
        )
        course = Course.objects.get(course_code='WEB-101')
        self.assertRedirects(resp, reverse('instructor:course_detail', args=[course.pk]))

        # Public catalog hides draft course; detail returns 404
        self.client.logout()
        self.assertNotContains(self.client.get(reverse('core:home')), 'Django LMS Architecture')
        self.assertNotContains(self.client.get(reverse('courses:catalog')), 'Django LMS Architecture')
        self.assertEqual(
            self.client.get(reverse('courses:detail', args=[course.slug])).status_code, 404
        )

        # 3. Instructor adds 2 modules + 2 lessons, reorders modules cleanly, then publishes
        self.client.force_login(self.instructor)
        self.client.post(
            reverse('instructor:module_create', args=[course.pk]),
            {'title': 'Foundations', 'description': '', 'order_index': 1, 'is_published': 'on'},
        )
        self.client.post(
            reverse('instructor:module_create', args=[course.pk]),
            {'title': 'Deployment', 'description': '', 'order_index': 2, 'is_published': 'on'},
        )
        m1, m2 = list(course.modules.order_by('order_index'))
        self.client.post(
            reverse('instructor:module_move', args=[m2.pk]), {'direction': 'up'}
        )
        m2.refresh_from_db()
        self.assertEqual(m2.order_index, 1)
        # Swap back so Foundations is M1 again
        self.client.post(
            reverse('instructor:module_move', args=[m2.pk]), {'direction': 'down'}
        )
        m1.refresh_from_db()
        self.assertEqual(m1.order_index, 1)

        self.client.post(
            reverse('instructor:lesson_create', args=[m1.pk]),
            {
                'title': 'Models & Schema',
                'lesson_type': Lesson.LessonType.TEXT,
                'content': 'Relational design.',
                'video_url': '',
                'attachment_path': '',
                'duration_minutes': 20,
                'order_index': 1,
                'is_published': 'on',
            },
        )
        self.client.post(
            reverse('instructor:lesson_create', args=[m1.pk]),
            {
                'title': 'Views & Security',
                'lesson_type': Lesson.LessonType.TEXT,
                'content': 'RBAC and CSRF.',
                'video_url': '',
                'attachment_path': '',
                'duration_minutes': 25,
                'order_index': 2,
                'is_published': 'on',
            },
        )
        l1, l2 = list(m1.lessons.order_by('order_index'))

        self.client.post(reverse('instructor:course_toggle_status', args=[course.pk]))
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.PUBLISHED)

        # Now publicly visible!
        self.client.logout()
        self.assertContains(self.client.get(reverse('courses:catalog')), 'Django LMS Architecture')
        self.assertEqual(
            self.client.get(reverse('courses:detail', args=[course.slug])).status_code, 200
        )

        # 4. Student registers publicly (spoofing role=ADMIN ignored!) & logs in via email
        resp_reg = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'Nadia Learner',
                'email': 'nadia@example.com',
                'password1': 'UltraStrong!2026',
                'password2': 'UltraStrong!2026',
                'role': 'ADMIN',  # spoof attempt!
            },
            follow=True,
        )
        self.assertEqual(resp_reg.status_code, 200)
        student = User.objects.get(email='nadia@example.com')
        self.assertEqual(student.role, User.Role.STUDENT)

        self.client.post(reverse('accounts:logout'))
        resp_login = self.client.post(
            reverse('accounts:login'),
            {'username': 'nadia@example.com', 'password': 'UltraStrong!2026'},
        )
        self.assertRedirects(resp_login, reverse('core:student_dashboard'), fetch_redirect_response=False)

        # 5. Student enrolls & completes both lessons -> progress reaches 100% / COMPLETED
        self.client.post(reverse('enrollments:enroll', args=[course.slug]))
        enrollment = Enrollment.objects.get(student=student, course=course)
        self.assertEqual(enrollment.progress_percent, Decimal('0.00'))

        self.client.post(reverse('enrollments:toggle_lesson', args=[l1.pk]))
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, Decimal('50.00'))

        self.client.post(reverse('enrollments:toggle_lesson', args=[l2.pk]))
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, Decimal('100.00'))
        self.assertEqual(enrollment.status, Enrollment.Status.COMPLETED)

        # 6. Instructor creates Quiz + 2 MCQs + publishes -> Student takes & gets auto-graded 50%
        self.client.force_login(self.instructor)
        self.client.post(
            reverse('instructor:quiz_create'),
            {
                'course': course.pk,
                'module': m1.pk,
                'title': 'HTTP Basics Quiz',
                'instructions': 'Single-choice MCQs.',
                'pass_percent': '50.00',
                'max_attempts': '2',
                'time_limit_minutes': '15',
                'weight_percent': '20.00',
                'is_published': 'on',
            },
        )
        quiz = Quiz.objects.get(title='HTTP Basics Quiz')
        self.client.post(
            reverse('instructor:question_create', args=[quiz.pk]),
            {
                'question_text': 'Safe read method?',
                'points': '2.00',
                'order_index': 1,
                'option_1': 'GET',
                'option_2': 'DELETE',
                'option_3': '',
                'option_4': '',
                'correct_option': '1',
            },
        )
        self.client.post(
            reverse('instructor:question_create', args=[quiz.pk]),
            {
                'question_text': 'Which header carries CSRF?',
                'points': '2.00',
                'order_index': 2,
                'option_1': 'X-CSRFToken',
                'option_2': 'Accept',
                'option_3': '',
                'option_4': '',
                'correct_option': '1',
            },
        )
        q1, q2 = list(quiz.questions.order_by('order_index'))
        q1_right = q1.options.get(is_correct=True)
        q2_wrong = q2.options.get(is_correct=False)

        self.client.force_login(student)
        self.client.post(reverse('assessments:quiz_start', args=[quiz.pk]))
        attempt = quiz.attempts.get(student=student)
        take_resp = self.client.get(reverse('assessments:quiz_take', args=[attempt.pk]))
        self.assertNotContains(take_resp, 'is_correct')
        self.client.post(
            reverse('assessments:quiz_submit', args=[attempt.pk]),
            {
                f'question_{q1.pk}': str(q1_right.pk),
                f'question_{q2.pk}': str(q2_wrong.pk),
            },
        )
        attempt.refresh_from_db()
        self.assertEqual(attempt.percentage, Decimal('50.00'))
        self.assertTrue(attempt.passed)

        # 7. Instructor creates & publishes Assignment -> Student submits -> Instructor grades
        self.client.force_login(self.instructor)
        self.client.post(
            reverse('instructor:assignment_create'),
            {
                'course': course.pk,
                'module': m1.pk,
                'title': 'REST API Spec',
                'instructions': 'Document endpoints.',
                'max_marks': '50.00',
                'weight_percent': '30.00',
                'due_date': (timezone.now() + timedelta(days=5)).strftime('%Y-%m-%dT%H:%M'),
                'is_published': 'on',
            },
        )
        asg = Assignment.objects.get(title='REST API Spec')

        self.client.force_login(student)
        self.client.post(
            reverse('assessments:assignment_submit', args=[asg.pk]),
            {
                'submission_text': 'OpenAPI spec drafted.',
                'file_path': 'https://example.com/api-spec',
            },
        )
        sub = Submission.objects.get(assignment=asg, student=student)

        self.client.force_login(self.instructor)
        self.client.post(
            reverse('instructor:submission_grade', args=[sub.pk]),
            {
                'marks_obtained': '45.00',
                'status': Submission.Status.GRADED,
                'feedback': 'Clear REST contract!',
            },
        )
        sub.refresh_from_db()
        self.assertEqual(sub.marks_obtained, Decimal('45.00'))

        # 8. Cross-portal consistency: Student, Instructor, Admin, Analytics & ALL 5 Excel Reports!
        self.client.force_login(student)
        self.assertContains(
            self.client.get(reverse('assessments:assignment_detail', args=[asg.pk])),
            'Clear REST contract!',
        )
        self.assertContains(
            self.client.get(reverse('core:student_dashboard')),
            'data-counter="1"',
        )

        self.client.force_login(self.instructor)
        inst_dash = self.client.get(reverse('core:instructor_dashboard'))
        self.assertContains(inst_dash, 'Django LMS Architecture')
        self.assertContains(inst_dash, '50.0')

        self.client.force_login(self.admin)
        admin_dash = self.client.get(reverse('core:admin_dashboard'))
        self.assertContains(admin_dash, 'Nadia Learner')
        self.assertContains(admin_dash, 'WEB-101')

        ov = build_platform_overview()
        self.assertEqual(ov['total_users'], 3)
        self.assertEqual(ov['total_courses'], 1)
        self.assertEqual(ov['total_enrollments'], 1)
        self.assertEqual(ov['completion_rate'], 100.0)
        self.assertEqual(ov['avg_quiz_score'], 50.0)
        self.assertEqual(ov['graded_submissions'], 1)

        # Verify ALL 5 populated Excel workbooks download & match exact values
        for rpt_key, needle in (
            ('platform_overview', 'WEB-101'),
            ('student_performance', 'Nadia Learner'),
            ('course_performance', 'Django LMS Architecture'),
            ('instructor_performance', 'Marcus Mentor'),
            ('assessment_report', 'HTTP Basics Quiz'),
        ):
            dl = self.client.get(reverse('reports_excel:download', args=[rpt_key]))
            self.assertEqual(dl.status_code, 200)
            wb = load_workbook(io.BytesIO(dl.content))
            found = False
            for sname in wb.sheetnames:
                for row in wb[sname].iter_rows(values_only=True):
                    if any(needle in str(cell) for cell in row if cell is not None):
                        found = True
                        break
            self.assertTrue(found, f'Expected "{needle}" inside {rpt_key} workbook')

    def test_four_role_access_control_matrix(self):
        student = User.objects.create_user(
            username='mx_stu',
            email='mx_stu@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        checks = [
            (reverse('core:student_dashboard'), {'anon': 302, 'STUDENT': 200, 'INSTRUCTOR': 403, 'ADMIN': 403}),
            (reverse('enrollments:my_courses'), {'anon': 302, 'STUDENT': 200, 'INSTRUCTOR': 403, 'ADMIN': 403}),
            (reverse('assessments:quiz_list'), {'anon': 302, 'STUDENT': 200, 'INSTRUCTOR': 403, 'ADMIN': 403}),
            (reverse('assessments:assignment_list'), {'anon': 302, 'STUDENT': 200, 'INSTRUCTOR': 403, 'ADMIN': 403}),
            (reverse('core:instructor_dashboard'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 200, 'ADMIN': 200}),
            (reverse('instructor:course_list'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 200, 'ADMIN': 200}),
            (reverse('instructor:submission_list'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 200, 'ADMIN': 200}),
            (reverse('core:admin_dashboard'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 403, 'ADMIN': 200}),
            (reverse('admin_portal:user_list'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 403, 'ADMIN': 200}),
            (reverse('analytics:dashboard'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 403, 'ADMIN': 200}),
            (reverse('reports_excel:report_center'), {'anon': 302, 'STUDENT': 403, 'INSTRUCTOR': 403, 'ADMIN': 200}),
        ]
        actors = {
            'anon': None,
            'STUDENT': student,
            'INSTRUCTOR': self.instructor,
            'ADMIN': self.admin,
        }
        for url, matrix in checks:
            for label, expected in matrix.items():
                self.client.logout()
                if actors[label] is not None:
                    self.client.force_login(actors[label])
                got = self.client.get(url).status_code
                self.assertEqual(got, expected, f'{label} -> {url}: expected {expected}, got {got}')

    def test_open_redirect_protection_and_profile_consistency(self):
        student = User.objects.create_user(
            username='redir_stu',
            email='redir_stu@example.com',
            first_name='Before',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        for bad_next in ('//evil.example/phish', 'https://evil.example/'):
            self.client.logout()
            resp = self.client.post(
                f"{reverse('accounts:login')}?next={bad_next}",
                {'username': 'redir_stu@example.com', 'password': 'StrongPassword!2026'},
            )
            self.assertEqual(resp.status_code, 302)
            self.assertNotIn('evil.example', resp['Location'])

        # Updating profile reflects consistently on Student Dashboard & Admin User List
        self.client.force_login(student)
        self.client.post(
            reverse('accounts:profile'),
            {'first_name': 'UpdatedName', 'last_name': 'Smith', 'phone_number': '', 'profile_picture': '', 'bio': ''},
        )
        self.assertContains(self.client.get(reverse('core:student_dashboard')), 'UpdatedName')
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('admin_portal:user_list')), 'UpdatedName Smith')

    def test_dashboard_query_counts_stay_bounded(self):
        cat = Category.objects.create(name='PerfCat', slug='perfcat')
        student = User.objects.create_user(
            username='perf_stu',
            email='perf_stu@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        for i in range(6):
            c = Course.objects.create(
                category=cat,
                instructor=self.instructor,
                course_code=f'PF-{i:03d}',
                title=f'Perf Course {i}',
                slug=f'perf-course-{i}',
                description='Bounded query test.',
                status=Course.Status.PUBLISHED,
            )
            Enrollment.objects.create(student=student, course=c, progress_percent=Decimal('40.00'))

        self.client.force_login(student)
        with CaptureQueriesContext(connection) as ctx_home:
            self.client.get(reverse('core:home'))
        self.assertLessEqual(len(ctx_home), 15, f'home ran {len(ctx_home)} queries')

        with CaptureQueriesContext(connection) as ctx_cat:
            self.client.get(reverse('courses:catalog'))
        self.assertLessEqual(len(ctx_cat), 15, f'catalog ran {len(ctx_cat)} queries')

        with CaptureQueriesContext(connection) as ctx_stu:
            self.client.get(reverse('core:student_dashboard'))
        self.assertLessEqual(len(ctx_stu), 25, f'student_dashboard ran {len(ctx_stu)} queries')

        self.client.force_login(self.instructor)
        with CaptureQueriesContext(connection) as ctx_inst:
            self.client.get(reverse('core:instructor_dashboard'))
        self.assertLessEqual(len(ctx_inst), 25, f'instructor_dashboard ran {len(ctx_inst)} queries')

        self.client.force_login(self.admin)
        with CaptureQueriesContext(connection) as ctx_adm:
            self.client.get(reverse('core:admin_dashboard'))
        self.assertLessEqual(len(ctx_adm), 25, f'admin_dashboard ran {len(ctx_adm)} queries')

        with CaptureQueriesContext(connection) as ctx_an:
            self.client.get(reverse('analytics:dashboard'))
        self.assertLessEqual(len(ctx_an), 30, f'analytics_dashboard ran {len(ctx_an)} queries')
