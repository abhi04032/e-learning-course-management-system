from datetime import timedelta
from decimal import Decimal

import numpy as np
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from assessments.models import Assignment, Question, QuestionOption, Quiz
from assessments.services import (
    grade_submission,
    record_quiz_response,
    start_quiz_attempt,
    submit_assignment,
    submit_quiz_attempt,
)
from courses.models import Category, Course
from enrollments.models import Enrollment

from .services import (
    AnalyticsFilters,
    build_assessment_analytics,
    build_course_analytics_df,
    build_enrollment_trends_df,
    build_instructor_analytics_df,
    build_platform_overview,
    build_student_performance_df,
    parse_analytics_filters,
    safe_numeric_stats,
)

User = get_user_model()


class AnalyticsServicesAndViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='an_admin',
            email='an_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.instructor = User.objects.create_user(
            username='an_inst',
            email='an_inst@example.com',
            first_name='Ada',
            last_name='Lovelace',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.student1 = User.objects.create_user(
            username='an_stu1',
            email='an_stu1@example.com',
            first_name='Grace',
            last_name='Hopper',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.student2 = User.objects.create_user(
            username='an_stu2',
            email='an_stu2@example.com',
            first_name='Alan',
            last_name='Turing',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
            is_active=False,
        )
        self.cat = Category.objects.create(name='Data Science', slug='data-science')
        self.course1 = Course.objects.create(
            category=self.cat,
            instructor=self.instructor,
            course_code='DS-101',
            title='Pandas Analytics',
            slug='pandas-analytics',
            description='Data analysis with Pandas.',
            status=Course.Status.PUBLISHED,
        )
        self.course2 = Course.objects.create(
            category=self.cat,
            instructor=self.instructor,
            course_code='DS-201',
            title='NumPy Draft',
            slug='numpy-draft',
            description='Draft course.',
            status=Course.Status.DRAFT,
        )
        self.enr1 = Enrollment.objects.create(
            student=self.student1,
            course=self.course1,
            status=Enrollment.Status.COMPLETED,
            progress_percent=Decimal('100.00'),
        )
        self.enr2 = Enrollment.objects.create(
            student=self.student2,
            course=self.course1,
            status=Enrollment.Status.ACTIVE,
            progress_percent=Decimal('50.00'),
        )
        self.quiz = Quiz.objects.create(
            course=self.course1,
            title='DataFrame Quiz',
            pass_percent=Decimal('50.00'),
            max_attempts=2,
            is_published=True,
        )
        q1 = Question.objects.create(
            quiz=self.quiz, question_text='Best library?', points=Decimal('2.00'), order_index=1
        )
        q1_ok = QuestionOption.objects.create(
            question=q1, option_text='Pandas', is_correct=True, order_index=1
        )
        att = start_quiz_attempt(self.quiz, self.student1)
        record_quiz_response(att, self.student1, q1, q1_ok)
        submit_quiz_attempt(att, self.student1)

        self.asg = Assignment.objects.create(
            course=self.course1,
            title='EDA Notebook',
            instructions='Analyze dataset.',
            max_marks=Decimal('100.00'),
            is_published=True,
        )
        sub = submit_assignment(self.asg, self.student1, submission_text='Done.')
        grade_submission(sub, self.instructor, Decimal('90.00'), 'Great work!')

    def test_platform_overview_and_numpy_stats(self):
        ov = build_platform_overview()
        self.assertEqual(ov['total_users'], 4)
        self.assertEqual(ov['active_users'], 3)
        self.assertEqual(ov['inactive_users'], 1)
        self.assertEqual(ov['total_students'], 2)
        self.assertEqual(ov['total_instructors'], 1)
        self.assertEqual(ov['total_courses'], 2)
        self.assertEqual(ov['published_courses'], 1)
        self.assertEqual(ov['draft_courses'], 1)
        self.assertEqual(ov['total_enrollments'], 2)
        self.assertEqual(ov['completed_enrollments'], 1)
        self.assertEqual(ov['completion_rate'], 50.0)
        self.assertEqual(ov['avg_progress'], 75.0)
        self.assertEqual(ov['avg_quiz_score'], 100.0)
        self.assertEqual(ov['quiz_pass_rate'], 100.0)
        self.assertEqual(ov['graded_submissions'], 1)

        # Safe NumPy handling on NaN / inf / empty inputs
        stats = safe_numeric_stats([10.0, np.nan, np.inf, 30.0])
        self.assertEqual(stats['mean'], 20.0)
        self.assertEqual(stats['median'], 20.0)
        self.assertEqual(safe_numeric_stats([])['mean'], 0.0)

    def test_pandas_dataframes_and_trends(self):
        trends = build_enrollment_trends_df()
        self.assertFalse(trends.empty)
        self.assertEqual(int(trends['Enrollments'].sum()), 2)

        courses_df = build_course_analytics_df()
        self.assertEqual(len(courses_df), 2)
        top = courses_df.iloc[0]
        self.assertEqual(top['Course Code'], 'DS-101')
        self.assertEqual(int(top['Enrollments']), 2)
        self.assertEqual(float(top['Avg Progress (%)']), 75.0)

        students_df = build_student_performance_df()
        self.assertEqual(len(students_df), 2)
        grace = students_df[students_df['Student Name'] == 'Grace Hopper'].iloc[0]
        self.assertEqual(float(grace['Avg Quiz Score (%)']), 100.0)
        self.assertEqual(float(grace['Avg Assignment Score (%)']), 90.0)

        inst_df = build_instructor_analytics_df()
        self.assertEqual(len(inst_df), 1)
        self.assertEqual(int(inst_df.iloc[0]['Total Courses']), 2)
        self.assertEqual(int(inst_df.iloc[0]['Total Enrollments']), 2)

        asm = build_assessment_analytics()
        self.assertEqual(len(asm['quizzes_df']), 1)
        self.assertEqual(len(asm['quiz_attempts_df']), 1)
        self.assertEqual(len(asm['assignments_df']), 1)
        self.assertEqual(len(asm['submissions_df']), 1)

    def test_filters_and_invalid_parameters(self):
        bad = parse_analytics_filters({
            'date_from': '2026-12-30',
            'date_to': '2026-12-01',
            'course': 'abc',
            'assessment_type': 'invalid',
        })
        self.assertFalse(bad.is_valid)
        self.assertGreaterEqual(len(bad.errors), 3)

        bad_fmt = parse_analytics_filters({'date_from': 'not-a-date'})
        self.assertFalse(bad_fmt.is_valid)

        # Future date range returns empty datasets cleanly
        future = (timezone.now() + timedelta(days=30)).date()
        f = AnalyticsFilters(date_from=future, date_to=future + timedelta(days=1))
        ov = build_platform_overview(f)
        self.assertEqual(ov['total_enrollments'], 0)
        self.assertTrue(build_enrollment_trends_df(f).empty)

        # Assessment type filter hides assignments when set to quiz
        qf = AnalyticsFilters(assessment_type='quiz')
        q_ov = build_platform_overview(qf)
        self.assertEqual(q_ov['total_submissions'], 0)
        self.assertEqual(q_ov['quiz_attempts_count'], 1)

    def test_analytics_dashboard_rbac_and_rendering(self):
        url = reverse('analytics:dashboard')
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.student1)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.instructor)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.admin)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Platform Analytics')
        self.assertContains(resp, 'DS-101')
        self.assertContains(resp, 'Grace Hopper')
        self.assertContains(resp, 'chart-bar-fill')

        # Invalid filter renders error banner cleanly without 500
        resp_bad = self.client.get(url, {'date_from': 'bad-date'})
        self.assertEqual(resp_bad.status_code, 200)
        self.assertContains(resp_bad, 'Invalid start date format')
