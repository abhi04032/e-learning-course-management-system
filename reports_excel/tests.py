from datetime import timedelta
from decimal import Decimal
import io

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from analytics.services import AnalyticsFilters
from assessments.models import Assignment, Question, QuestionOption, Quiz
from assessments.services import (
    record_quiz_response,
    start_quiz_attempt,
    submit_assignment,
    submit_quiz_attempt,
)
from courses.models import Category, Course
from enrollments.models import Enrollment

from .builders import (
    REPORT_REGISTRY,
    safe_filename,
    sanitize_excel_value,
)

User = get_user_model()


class ExcelReportsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='xls_admin',
            email='xls_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.instructor = User.objects.create_user(
            username='xls_inst',
            email='xls_inst@example.com',
            first_name='Ada',
            last_name='Lovelace',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        # Include a potential formula-injection payload in student first_name!
        self.student = User.objects.create_user(
            username='xls_stu',
            email='xls_stu@example.com',
            first_name='=CMD|"/C calc"!A0',
            last_name='Learner',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.cat = Category.objects.create(name='Analytics', slug='analytics')
        self.course = Course.objects.create(
            category=self.cat,
            instructor=self.instructor,
            course_code='EX-101',
            title='Excel Mastery',
            slug='excel-mastery',
            description='OpenPyXL reporting.',
            status=Course.Status.PUBLISHED,
        )
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            progress_percent=Decimal('80.00'),
        )
        self.quiz = Quiz.objects.create(
            course=self.course,
            title='Formula Safety Quiz',
            pass_percent=Decimal('50.00'),
            is_published=True,
        )
        q1 = Question.objects.create(
            quiz=self.quiz, question_text='What prevents injection?', points=Decimal('5.00'), order_index=1
        )
        ok_opt = QuestionOption.objects.create(
            question=q1, option_text='Prefix quote', is_correct=True, order_index=1
        )
        att = start_quiz_attempt(self.quiz, self.student)
        record_quiz_response(att, self.student, q1, ok_opt)
        submit_quiz_attempt(att, self.student)

        self.asg = Assignment.objects.create(
            course=self.course,
            title='Workbook Task',
            instructions='Export safe xlsx.',
            max_marks=Decimal('50.00'),
            is_published=True,
        )
        submit_assignment(self.asg, self.student, submission_text='+SUM(1,2) safe test')

    def test_sanitize_excel_value_and_safe_filename(self):
        self.assertEqual(sanitize_excel_value('=1+1'), "'=1+1")
        self.assertEqual(sanitize_excel_value('+SUM(A1:A2)'), "'+SUM(A1:A2)")
        self.assertEqual(sanitize_excel_value('-10+5'), "'-10+5")
        self.assertEqual(sanitize_excel_value('@evil'), "'@evil")
        self.assertEqual(sanitize_excel_value('  =1+1'), "'  =1+1")
        self.assertEqual(sanitize_excel_value('Normal Text'), 'Normal Text')
        # Numbers stay genuine numeric types
        self.assertEqual(sanitize_excel_value(42), 42)
        self.assertIsInstance(sanitize_excel_value(42), int)
        self.assertEqual(sanitize_excel_value(99.5), 99.5)
        self.assertIsInstance(sanitize_excel_value(99.5), float)

        fname = safe_filename('../../evil report!')
        self.assertTrue(fname.startswith('lumina_evil_report_'))
        self.assertTrue(fname.endswith('.xlsx'))
        self.assertNotIn('..', fname)
        self.assertNotIn('/', fname)

    def test_all_five_workbooks_valid_and_formula_safe(self):
        self.client.force_login(self.admin)
        expected_sheets = {
            'platform_overview': ['Executive Summary', 'Course Snapshot', 'Enrollment Trends'],
            'student_performance': ['Summary', 'Student Performance'],
            'course_performance': ['Summary', 'Course Performance'],
            'instructor_performance': ['Summary', 'Instructor Performance'],
            'assessment_report': [
                'Summary',
                'Quiz Summary',
                'Quiz Attempts',
                'Assignment Summary',
                'Assignment Submissions',
            ],
        }
        for key, sheets in expected_sheets.items():
            resp = self.client.get(reverse('reports_excel:download', args=[key]))
            self.assertEqual(resp.status_code, 200, f'Failed downloading {key}')
            self.assertEqual(
                resp['Content-Type'],
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            )
            self.assertIn('attachment; filename="lumina_', resp['Content-Disposition'])
            self.assertEqual(resp['X-Content-Type-Options'], 'nosniff')
            self.assertEqual(resp['Cache-Control'], 'no-store')

            # Confirm valid .xlsx by loading with OpenPyXL
            wb = load_workbook(io.BytesIO(resp.content))
            self.assertEqual(wb.sheetnames, sheets)
            for sname in sheets:
                ws = wb[sname]
                self.assertEqual(ws.freeze_panes, 'A5')
                self.assertIsNotNone(ws.auto_filter.ref)
                # Ensure no password hash leaked anywhere
                for row in ws.iter_rows(values_only=True):
                    for cell_val in row:
                        if isinstance(cell_val, str):
                            self.assertNotIn('pbkdf2_sha256', cell_val)

            if key == 'student_performance':
                ws = wb['Student Performance']
                # Row 5 contains the student whose first_name starts with '='
                names = [row[1] for row in ws.iter_rows(min_row=5, values_only=True)]
                self.assertTrue(any(isinstance(n, str) and n.startswith("'=CMD") for n in names))

    def test_empty_dataset_export_valid(self):
        future = (timezone.now() + timedelta(days=90)).date()
        filters = AnalyticsFilters(date_from=future, date_to=future + timedelta(days=1))
        for key, meta in REPORT_REGISTRY.items():
            wb = meta['builder'](filters)
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            loaded = load_workbook(buf)
            self.assertGreaterEqual(len(loaded.sheetnames), 2)

    def test_report_center_and_download_rbac_and_errors(self):
        center_url = reverse('reports_excel:report_center')
        dl_url = reverse('reports_excel:download', args=['platform_overview'])

        # Unauthenticated -> 302 login
        self.assertEqual(self.client.get(center_url).status_code, 302)
        self.assertEqual(self.client.get(dl_url).status_code, 302)

        # Student & Instructor -> 403
        for user in (self.student, self.instructor):
            self.client.force_login(user)
            self.assertEqual(self.client.get(center_url).status_code, 403)
            for key in REPORT_REGISTRY:
                self.assertEqual(
                    self.client.get(reverse('reports_excel:download', args=[key])).status_code,
                    403,
                )

        # Admin -> 200, unknown report -> 404, invalid filter -> redirect
        self.client.force_login(self.admin)
        resp = self.client.get(center_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Report Center')
        self.assertContains(resp, 'Platform Overview Report')
        self.assertEqual(
            self.client.get(reverse('reports_excel:download', args=['does_not_exist'])).status_code,
            404,
        )
        resp_bad = self.client.get(dl_url, {'date_from': 'invalid'}, follow=True)
        self.assertRedirects(resp_bad, center_url)
        self.assertContains(resp_bad, 'Invalid start date format')
