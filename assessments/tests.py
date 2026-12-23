from datetime import timedelta
from decimal import Decimal
import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from courses.models import Category, Course, Module
from enrollments.models import Enrollment

from .models import (
    Assignment,
    Question,
    QuestionOption,
    Quiz,
    QuizAttempt,
    QuizResponse,
    Submission,
)
from .services import (
    check_can_manage_course_assessments,
    finalize_expired_attempt,
    get_attempt_deadline,
    get_attempt_remaining_seconds,
    get_student_safe_quiz_questions,
    grade_submission,
    is_attempt_expired,
    is_quiz_available,
    record_quiz_response,
    start_quiz_attempt,
    submit_assignment,
    submit_quiz_attempt,
)

User = get_user_model()


class AssessmentsBaseTestCase(TestCase):
    """Shared fixtures for Quiz, Question, Attempt, Response, and Assignment tests."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='asm_admin',
            email='asm_admin@example.com',
            password='StrongPassword!2026',
            role=User.Role.ADMIN,
        )
        self.instructor = User.objects.create_user(
            username='asm_instructor',
            email='asm_instructor@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.other_instructor = User.objects.create_user(
            username='other_instructor',
            email='other_instructor@example.com',
            password='StrongPassword!2026',
            role=User.Role.INSTRUCTOR,
        )
        self.student = User.objects.create_user(
            username='asm_student',
            email='asm_student@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username='other_student',
            email='other_student@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )
        self.unenrolled_student = User.objects.create_user(
            username='unenrolled_student',
            email='unenrolled@example.com',
            password='StrongPassword!2026',
            role=User.Role.STUDENT,
        )

        self.category = Category.objects.create(name='Databases', slug='databases')
        self.course = Course.objects.create(
            category=self.category,
            instructor=self.instructor,
            course_code='DB-101',
            title='SQL Mastery',
            slug='sql-mastery',
            description='Learn relational databases and SQL.',
            status=Course.Status.PUBLISHED,
        )
        self.other_course = Course.objects.create(
            category=self.category,
            instructor=self.other_instructor,
            course_code='DB-201',
            title='NoSQL Systems',
            slug='nosql-systems',
            description='Alternative database paradigms.',
            status=Course.Status.PUBLISHED,
        )
        self.module = Module.objects.create(
            course=self.course, title='Module 1', order_index=1
        )
        self.other_module = Module.objects.create(
            course=self.other_course, title='Other Mod 1', order_index=1
        )

        Enrollment.objects.create(student=self.student, course=self.course)
        Enrollment.objects.create(student=self.other_student, course=self.course)

        now = timezone.now()
        self.quiz = Quiz.objects.create(
            course=self.course,
            module=self.module,
            title='SQL Basics Quiz',
            instructions='Answer all questions.',
            pass_percent=Decimal('60.00'),
            max_attempts=2,
            is_published=True,
            available_from=now - timedelta(hours=1),
            available_until=now + timedelta(hours=1),
        )
        self.q1 = Question.objects.create(
            quiz=self.quiz,
            question_text='Which clause filters rows?',
            points=Decimal('2.00'),
            order_index=1,
        )
        self.q1_correct = QuestionOption.objects.create(
            question=self.q1,
            option_text='WHERE',
            is_correct=True,
            order_index=1,
        )
        self.q1_wrong = QuestionOption.objects.create(
            question=self.q1,
            option_text='ORDER BY',
            is_correct=False,
            order_index=2,
        )
        self.q2 = Question.objects.create(
            quiz=self.quiz,
            question_text='Which key uniquely identifies a row?',
            points=Decimal('3.00'),
            order_index=2,
        )
        self.q2_correct = QuestionOption.objects.create(
            question=self.q2,
            option_text='Primary Key',
            is_correct=True,
            order_index=1,
        )
        self.q2_wrong = QuestionOption.objects.create(
            question=self.q2,
            option_text='Foreign Index',
            is_correct=False,
            order_index=2,
        )


class QuizAndQuestionTests(AssessmentsBaseTestCase):
    """Tests for Quiz, Question, QuestionOption validation and safe payloads."""

    def test_quiz_creation_and_course_validation(self):
        self.assertEqual(self.quiz.course, self.course)
        self.assertTrue(is_quiz_available(self.quiz))

        bad_mod_quiz = Quiz(
            course=self.course,
            module=self.other_module,
            title='Bad Module Quiz',
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_mod_quiz.full_clean()
        self.assertIn('module', ctx.exception.message_dict)

        now = timezone.now()
        bad_dates_quiz = Quiz(
            course=self.course,
            title='Bad Window',
            available_from=now + timedelta(days=2),
            available_until=now + timedelta(days=1),
        )
        with self.assertRaises(ValidationError) as ctx2:
            bad_dates_quiz.full_clean()
        self.assertIn('available_until', ctx2.exception.message_dict)

    def test_quiz_availability_checks(self):
        now = timezone.now()
        self.quiz.is_published = False
        self.assertFalse(is_quiz_available(self.quiz, now))

        self.quiz.is_published = True
        self.quiz.available_from = now + timedelta(hours=2)
        self.quiz.available_until = now + timedelta(hours=4)
        self.assertFalse(is_quiz_available(self.quiz, now))

        self.quiz.available_from = now - timedelta(hours=4)
        self.quiz.available_until = now - timedelta(hours=2)
        self.assertFalse(is_quiz_available(self.quiz, now))

    def test_single_choice_mcq_and_question_constraints(self):
        # Duplicate order_index inside same quiz blocked
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Question.objects.create(
                    quiz=self.quiz,
                    question_text='Duplicate Q',
                    points=Decimal('1.00'),
                    order_index=1,
                )

        # Marking a second option correct on the same question blocked
        second_correct = QuestionOption(
            question=self.q1,
            option_text='GROUP BY',
            is_correct=True,
            order_index=3,
        )
        with self.assertRaises(ValidationError) as ctx:
            second_correct.full_clean()
        self.assertIn('is_correct', ctx.exception.message_dict)

    def test_student_safe_payload_hides_correct_answers(self):
        payload = get_student_safe_quiz_questions(self.quiz)
        self.assertEqual(len(payload), 2)
        for q_dict in payload:
            for opt_dict in q_dict['options']:
                self.assertNotIn('is_correct', opt_dict)

    def test_assessment_management_permission_helper(self):
        check_can_manage_course_assessments(self.admin, self.course)
        check_can_manage_course_assessments(self.instructor, self.course)
        with self.assertRaises(PermissionDenied):
            check_can_manage_course_assessments(self.other_instructor, self.course)
        with self.assertRaises(PermissionDenied):
            check_can_manage_course_assessments(self.student, self.course)


class QuizAttemptAndGradingTests(AssessmentsBaseTestCase):
    """Tests for QuizAttempt, QuizResponse, automatic MCQ grading & snapshots."""

    def test_attempt_eligibility_and_availability_guards(self):
        # Non-student rejected
        with self.assertRaises(ValidationError):
            start_quiz_attempt(self.quiz, self.instructor)
        # Unenrolled student rejected
        with self.assertRaises(ValidationError):
            start_quiz_attempt(self.quiz, self.unenrolled_student)
        # Unpublished quiz rejected
        self.quiz.is_published = False
        self.quiz.save()
        with self.assertRaises(ValidationError):
            start_quiz_attempt(self.quiz, self.student)

    def test_attempt_limit_and_concurrent_attempt_guard(self):
        a1 = start_quiz_attempt(self.quiz, self.student)
        self.assertEqual(a1.attempt_number, 1)
        # Cannot start a second attempt while #1 is unsubmitted
        with self.assertRaises(ValidationError):
            start_quiz_attempt(self.quiz, self.student)

        submit_quiz_attempt(a1, self.student)
        a2 = start_quiz_attempt(self.quiz, self.student)
        self.assertEqual(a2.attempt_number, 2)
        submit_quiz_attempt(a2, self.student)

        # Exceeding max_attempts (2) blocked
        with self.assertRaises(ValidationError):
            start_quiz_attempt(self.quiz, self.student)

    def test_response_ownership_cross_question_and_duplicate_guards(self):
        attempt = start_quiz_attempt(self.quiz, self.student)

        # Another student cannot record or submit responses on this attempt
        with self.assertRaises(PermissionDenied):
            record_quiz_response(
                attempt, self.other_student, self.q1, self.q1_correct
            )
        with self.assertRaises(PermissionDenied):
            submit_quiz_attempt(attempt, self.other_student)

        # Option from another question rejected
        with self.assertRaises(ValidationError):
            record_quiz_response(
                attempt, self.student, self.q1, self.q2_correct
            )

        # Question from another quiz rejected
        other_quiz = Quiz.objects.create(
            course=self.other_course, title='Other Quiz', is_published=True
        )
        other_q = Question.objects.create(
            quiz=other_quiz, question_text='Other Q', points=Decimal('1.00')
        )
        with self.assertRaises(ValidationError):
            record_quiz_response(attempt, self.student, other_q, None)

        # Valid response recorded with neutral pre-submit snapshot
        r1 = record_quiz_response(
            attempt, self.student, self.q1, self.q1_correct
        )
        self.assertFalse(r1.is_correct)
        self.assertEqual(r1.points_awarded, Decimal('0.00'))

        # Duplicate response blocked
        with self.assertRaises(ValidationError):
            record_quiz_response(
                attempt, self.student, self.q1, self.q1_wrong
            )

    def test_auto_grading_score_calculation_and_snapshot_preservation(self):
        attempt = start_quiz_attempt(self.quiz, self.student)
        # Q1 (2 pts): correct; Q2 (3 pts): wrong => 2/5 = 40.00% (fail vs 60.00%)
        r1 = record_quiz_response(attempt, self.student, self.q1, self.q1_correct)
        r2 = record_quiz_response(attempt, self.student, self.q2, self.q2_wrong)
        graded = submit_quiz_attempt(attempt, self.student)

        self.assertEqual(graded.score_obtained, Decimal('2.00'))
        self.assertEqual(graded.max_score, Decimal('5.00'))
        self.assertEqual(graded.percentage, Decimal('40.00'))
        self.assertFalse(graded.passed)
        self.assertTrue(graded.is_submitted)

        r1.refresh_from_db()
        r2.refresh_from_db()
        self.assertTrue(r1.is_correct)
        self.assertEqual(r1.points_awarded, Decimal('2.00'))
        self.assertFalse(r2.is_correct)
        self.assertEqual(r2.points_awarded, Decimal('0.00'))

        # Double-submit blocked
        with self.assertRaises(ValidationError):
            submit_quiz_attempt(attempt, self.student)

        # Modifying question points later MUST NOT change saved snapshot
        self.q1.points = Decimal('10.00')
        self.q1.save()
        graded.refresh_from_db()
        r1.refresh_from_db()
        self.assertEqual(graded.score_obtained, Decimal('2.00'))
        self.assertEqual(graded.max_score, Decimal('5.00'))
        self.assertEqual(r1.points_awarded, Decimal('2.00'))

        # Second attempt answering both right passes with updated max_score (13.00)
        attempt2 = start_quiz_attempt(self.quiz, self.student)
        record_quiz_response(attempt2, self.student, self.q1, self.q1_correct)
        record_quiz_response(attempt2, self.student, self.q2, self.q2_correct)
        graded2 = submit_quiz_attempt(attempt2, self.student)
        self.assertEqual(graded2.score_obtained, Decimal('13.00'))
        self.assertEqual(graded2.max_score, Decimal('13.00'))
        self.assertEqual(graded2.percentage, Decimal('100.00'))
        self.assertTrue(graded2.passed)


class AssignmentAndSubmissionTests(AssessmentsBaseTestCase):
    """Tests for Assignment, Submission, late detection, and grading."""

    def setUp(self):
        super().setUp()
        self.assignment = Assignment.objects.create(
            course=self.course,
            module=self.module,
            title='ER Diagram Exercise',
            instructions='Design a normalized 3NF schema.',
            max_marks=Decimal('50.00'),
            due_date=timezone.now() + timedelta(days=2),
            is_published=True,
        )

    def test_assignment_module_course_validation(self):
        bad_asg = Assignment(
            course=self.course,
            module=self.other_module,
            title='Wrong Module',
            instructions='Invalid.',
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_asg.full_clean()
        self.assertIn('module', ctx.exception.message_dict)

    def test_submission_on_time_duplicate_and_unenrolled_guards(self):
        # Unenrolled student rejected
        with self.assertRaises(ValidationError):
            submit_assignment(
                self.assignment,
                self.unenrolled_student,
                submission_text='Attempt.',
            )
        # Empty submission rejected
        with self.assertRaises(ValidationError):
            submit_assignment(self.assignment, self.student)

        sub = submit_assignment(
            self.assignment,
            self.student,
            submission_text='Completed ER diagram attached.',
            file_path='submissions/er_diagram.pdf',
        )
        self.assertFalse(sub.is_late)
        self.assertEqual(sub.status, Submission.Status.SUBMITTED)

        # Duplicate submission blocked
        with self.assertRaises(ValidationError):
            submit_assignment(
                self.assignment,
                self.student,
                submission_text='Second copy.',
            )

    def test_late_submission_detection(self):
        past_asg = Assignment.objects.create(
            course=self.course,
            title='Past Due Exercise',
            instructions='Late test.',
            max_marks=Decimal('20.00'),
            due_date=timezone.now() - timedelta(hours=3),
            is_published=True,
        )
        sub = submit_assignment(
            past_asg,
            self.student,
            submission_text='Submitting late.',
        )
        self.assertTrue(sub.is_late)

    def test_grading_permissions_marks_validation_and_feedback(self):
        sub = submit_assignment(
            self.assignment,
            self.student,
            submission_text='My final work.',
        )
        # Student cannot grade own submission
        with self.assertRaises(PermissionDenied):
            grade_submission(sub, self.student, Decimal('50.00'), 'Self A+')
        # Another student cannot grade
        with self.assertRaises(PermissionDenied):
            grade_submission(sub, self.other_student, Decimal('45.00'))
        # Instructor of a different course cannot grade
        with self.assertRaises(PermissionDenied):
            grade_submission(sub, self.other_instructor, Decimal('45.00'))

        # Out-of-range marks rejected
        with self.assertRaises(ValidationError):
            grade_submission(sub, self.instructor, Decimal('55.00'))
        with self.assertRaises(ValidationError):
            grade_submission(sub, self.instructor, Decimal('-1.00'))

        # Owning instructor grades successfully
        graded = grade_submission(
            sub,
            self.instructor,
            Decimal('44.50'),
            feedback='Well normalized schema.',
        )
        self.assertEqual(graded.status, Submission.Status.GRADED)
        self.assertEqual(graded.marks_obtained, Decimal('44.50'))
        self.assertEqual(graded.feedback, 'Well normalized schema.')
        self.assertEqual(graded.graded_by, self.instructor)
        self.assertIsNotNone(graded.graded_at)

        # Admin can also update grade
        admin_graded = grade_submission(
            sub,
            self.admin,
            Decimal('46.00'),
            feedback='Reviewed by admin.',
        )
        self.assertEqual(admin_graded.graded_by, self.admin)
        self.assertEqual(admin_graded.marks_obtained, Decimal('46.00'))


class StudentAssessmentPortalViewTests(AssessmentsBaseTestCase):
    """End-to-end Stage 5 tests for Student Quizzes, Results, Assignments & RBAC."""

    def setUp(self):
        super().setUp()
        now = timezone.now()
        self.quiz.time_limit_minutes = 15
        self.quiz.save(update_fields=['time_limit_minutes'])

        # Draft quiz on enrolled course — must NEVER appear to students
        self.draft_quiz = Quiz.objects.create(
            course=self.course,
            title='Hidden Draft Quiz',
            instructions='Not ready yet.',
            is_published=False,
        )
        # Published quiz on unenrolled course — must NOT appear / must 403 on detail
        self.unenrolled_quiz = Quiz.objects.create(
            course=self.other_course,
            title='NoSQL Secrets Quiz',
            instructions='Only for DB-201 students.',
            is_published=True,
        )
        # Expired published quiz on enrolled course
        self.expired_quiz = Quiz.objects.create(
            course=self.course,
            title='Closed Window Quiz',
            instructions='Past availability.',
            is_published=True,
            available_from=now - timedelta(days=5),
            available_until=now - timedelta(days=1),
        )
        Question.objects.create(
            quiz=self.expired_quiz,
            question_text='Old question?',
            points=Decimal('1.00'),
            order_index=1,
        )
        # Empty published quiz on enrolled course
        self.empty_quiz = Quiz.objects.create(
            course=self.course,
            title='Empty Quiz',
            instructions='No questions yet.',
            is_published=True,
        )

        # Assignments
        self.assignment = Assignment.objects.create(
            course=self.course,
            module=self.module,
            title='ER Modeling Project',
            instructions='Submit normalized 3NF schema notes.',
            max_marks=Decimal('50.00'),
            due_date=now + timedelta(days=3),
            is_published=True,
        )
        self.overdue_assignment = Assignment.objects.create(
            course=self.course,
            title='Late Report Task',
            instructions='Submit retrospective.',
            max_marks=Decimal('25.00'),
            due_date=now - timedelta(days=2),
            is_published=True,
        )
        self.draft_assignment = Assignment.objects.create(
            course=self.course,
            title='Draft Assignment',
            instructions='Hidden.',
            is_published=False,
        )
        self.other_assignment = Assignment.objects.create(
            course=self.other_course,
            title='NoSQL Benchmark',
            instructions='Other course only.',
            is_published=True,
        )

    def _login(self, user):
        self.client.force_login(user)

    def test_quiz_list_filtering_empty_state_and_rbac(self):
        # Unauthenticated redirects to login
        resp = self.client.get(reverse('assessments:quiz_list'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp['Location'])

        # Instructor / Admin blocked from student quiz portal
        self._login(self.instructor)
        self.assertEqual(self.client.get(reverse('assessments:quiz_list')).status_code, 403)
        self._login(self.admin)
        self.assertEqual(self.client.get(reverse('assessments:quiz_list')).status_code, 403)

        # Enrolled student sees published enrolled quizzes only
        self._login(self.student)
        resp = self.client.get(reverse('assessments:quiz_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'SQL Basics Quiz')
        self.assertContains(resp, 'Closed Window Quiz')
        self.assertNotContains(resp, 'Hidden Draft Quiz')
        self.assertNotContains(resp, 'NoSQL Secrets Quiz')

        # Search and state filters
        resp_q = self.client.get(reverse('assessments:quiz_list'), {'q': 'Basics'})
        self.assertContains(resp_q, 'SQL Basics Quiz')
        self.assertNotContains(resp_q, 'Closed Window Quiz')

        resp_state = self.client.get(reverse('assessments:quiz_list'), {'state': 'closed'})
        self.assertContains(resp_state, 'Closed Window Quiz')
        self.assertNotContains(resp_state, 'SQL Basics Quiz')

        # Empty state for unenrolled student
        self._login(self.unenrolled_student)
        resp_empty = self.client.get(reverse('assessments:quiz_list'))
        self.assertEqual(resp_empty.status_code, 200)
        self.assertContains(resp_empty, 'No Quizzes Available Yet')

    def test_quiz_detail_instructions_and_access_control(self):
        self._login(self.student)
        resp = self.client.get(reverse('assessments:quiz_detail', args=[self.quiz.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'SQL Basics Quiz')
        self.assertContains(resp, 'Answer all questions.')
        self.assertContains(resp, '60.00%')
        self.assertContains(resp, '15m')
        self.assertContains(resp, 'Start Quiz')

        # Draft quiz returns 404
        self.assertEqual(
            self.client.get(reverse('assessments:quiz_detail', args=[self.draft_quiz.pk])).status_code,
            404,
        )

        # Unenrolled student gets 403
        self._login(self.unenrolled_student)
        self.assertEqual(
            self.client.get(reverse('assessments:quiz_detail', args=[self.quiz.pk])).status_code,
            403,
        )

    def test_quiz_start_guards_and_post_only(self):
        self._login(self.student)
        start_url = reverse('assessments:quiz_start', args=[self.quiz.pk])

        # GET rejected with 405
        self.assertEqual(self.client.get(start_url).status_code, 405)

        # Draft quiz returns 404
        self.assertEqual(
            self.client.post(reverse('assessments:quiz_start', args=[self.draft_quiz.pk])).status_code,
            404,
        )

        # Empty quiz cannot start
        resp_empty = self.client.post(
            reverse('assessments:quiz_start', args=[self.empty_quiz.pk]),
            follow=True,
        )
        self.assertContains(resp_empty, 'does not have any questions yet')
        self.assertEqual(QuizAttempt.objects.filter(quiz=self.empty_quiz).count(), 0)

        # Expired quiz cannot start
        resp_exp = self.client.post(
            reverse('assessments:quiz_start', args=[self.expired_quiz.pk]),
            follow=True,
        )
        self.assertContains(resp_exp, 'not currently available')
        self.assertEqual(QuizAttempt.objects.filter(quiz=self.expired_quiz).count(), 0)

        # Unenrolled student gets 403
        self._login(self.unenrolled_student)
        self.assertEqual(self.client.post(start_url).status_code, 403)

    def test_quiz_take_submit_auto_grade_result_and_privacy(self):
        self._login(self.student)

        # Start quiz attempt #1
        resp = self.client.post(reverse('assessments:quiz_start', args=[self.quiz.pk]))
        self.assertEqual(resp.status_code, 302)
        attempt = QuizAttempt.objects.get(quiz=self.quiz, student=self.student, attempt_number=1)
        take_url = reverse('assessments:quiz_take', args=[attempt.pk])
        submit_url = reverse('assessments:quiz_submit', args=[attempt.pk])
        result_url = reverse('assessments:quiz_result', args=[attempt.pk])
        self.assertRedirects(resp, take_url)

        # Take page renders safe questions, animation hooks, timer, and NEVER exposes is_correct
        resp_take = self.client.get(take_url)
        self.assertEqual(resp_take.status_code, 200)
        self.assertContains(resp_take, 'quiz-question-panel')
        self.assertContains(resp_take, 'quiz-countdown-timer')
        self.assertContains(resp_take, 'quiz-confirm-modal')
        self.assertContains(resp_take, 'Which clause filters rows?')
        self.assertNotContains(resp_take, 'is_correct')

        # Viewing results before submitting redirects back to quiz_take
        resp_premature = self.client.get(result_url)
        self.assertRedirects(resp_premature, take_url)

        # Other student CANNOT take, submit, or view results
        self._login(self.other_student)
        self.assertEqual(self.client.get(take_url).status_code, 403)
        self.assertEqual(self.client.post(submit_url).status_code, 403)
        self.assertEqual(self.client.get(result_url).status_code, 403)

        # Student submits with Q1 right, Q2 forged cross-question option (q1_correct),
        # plus forged client-side score/passed fields — server MUST ignore forged fields.
        self._login(self.student)
        resp_sub = self.client.post(
            submit_url,
            {
                f'question_{self.q1.pk}': str(self.q1_correct.pk),
                f'question_{self.q2.pk}': str(self.q1_correct.pk),  # cross-question!
                'score_obtained': '999.00',
                'percentage': '100.00',
                'passed': 'true',
                'is_correct': 'true',
            },
        )
        self.assertRedirects(resp_sub, result_url)

        attempt.refresh_from_db()
        self.assertTrue(attempt.is_submitted)
        self.assertEqual(attempt.score_obtained, Decimal('2.00'))
        self.assertEqual(attempt.max_score, Decimal('5.00'))
        self.assertEqual(attempt.percentage, Decimal('40.00'))
        self.assertFalse(attempt.passed)

        # Already-submitted take redirects to result; double submit is safe no-op redirect
        self.assertRedirects(self.client.get(take_url), result_url)
        self.assertRedirects(self.client.post(submit_url), result_url)

        # Result page renders animated score badge, answer review & counts
        resp_res = self.client.get(result_url)
        self.assertEqual(resp_res.status_code, 200)
        self.assertContains(resp_res, 'result-score-badge')
        self.assertContains(resp_res, 'data-counter="40.00"')
        self.assertContains(resp_res, '1 / 2 Correct')
        self.assertContains(resp_res, 'Did Not Pass')
        self.assertContains(resp_res, 'Primary Key')  # correct answer shown post-submit
        self.assertContains(resp_res, 'Unanswered')  # cross-question forged option safely dropped

        # Attempt #2 passes with 100%, then attempt #3 is blocked (max_attempts=2)
        self.client.post(reverse('assessments:quiz_start', args=[self.quiz.pk]))
        attempt2 = QuizAttempt.objects.get(quiz=self.quiz, student=self.student, attempt_number=2)
        self.client.post(
            reverse('assessments:quiz_submit', args=[attempt2.pk]),
            {
                f'question_{self.q1.pk}': str(self.q1_correct.pk),
                f'question_{self.q2.pk}': str(self.q2_correct.pk),
            },
        )
        attempt2.refresh_from_db()
        self.assertTrue(attempt2.passed)
        self.assertEqual(attempt2.percentage, Decimal('100.00'))

        resp_limit = self.client.post(
            reverse('assessments:quiz_start', args=[self.quiz.pk]),
            follow=True,
        )
        self.assertContains(resp_limit, 'Maximum allowed attempts (2) reached')
        self.assertEqual(
            QuizAttempt.objects.filter(quiz=self.quiz, student=self.student).count(),
            2,
        )

    def test_assignment_list_detail_submission_feedback_and_privacy(self):
        # Unauthenticated redirects
        self.assertEqual(
            self.client.get(reverse('assessments:assignment_list')).status_code, 302
        )
        # Non-student gets 403
        self._login(self.instructor)
        self.assertEqual(
            self.client.get(reverse('assessments:assignment_list')).status_code, 403
        )

        # Enrolled student sees published enrolled assignments only
        self._login(self.student)
        resp = self.client.get(reverse('assessments:assignment_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'ER Modeling Project')
        self.assertContains(resp, 'Late Report Task')
        self.assertNotContains(resp, 'Draft Assignment')
        self.assertNotContains(resp, 'NoSQL Benchmark')

        # Status filter for overdue
        resp_overdue = self.client.get(
            reverse('assessments:assignment_list'), {'state': 'overdue'}
        )
        self.assertContains(resp_overdue, 'Late Report Task')
        self.assertNotContains(resp_overdue, 'ER Modeling Project')

        # Unenrolled student gets 403 on detail & submit, and sees empty state on list
        self._login(self.unenrolled_student)
        self.assertContains(
            self.client.get(reverse('assessments:assignment_list')),
            'No Assignments Yet',
        )
        self.assertEqual(
            self.client.get(reverse('assessments:assignment_detail', args=[self.assignment.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse('assessments:assignment_submit', args=[self.assignment.pk]),
                {'submission_text': 'Sneak'},
            ).status_code,
            403,
        )

        # Draft assignment returns 404
        self._login(self.student)
        self.assertEqual(
            self.client.get(reverse('assessments:assignment_detail', args=[self.draft_assignment.pk])).status_code,
            404,
        )

        # Empty submission rejected with inline validation error
        submit_url = reverse('assessments:assignment_submit', args=[self.assignment.pk])
        detail_url = reverse('assessments:assignment_detail', args=[self.assignment.pk])
        resp_empty_sub = self.client.post(submit_url, {'submission_text': '   ', 'file_path': ''})
        self.assertEqual(resp_empty_sub.status_code, 200)
        self.assertContains(resp_empty_sub, 'Please enter your submission text')
        self.assertEqual(Submission.objects.filter(assignment=self.assignment).count(), 0)

        # Valid on-time submission succeeds
        resp_ok = self.client.post(
            submit_url,
            {
                'submission_text': 'Completed normalized ER schema.',
                'file_path': 'https://example.com/er-schema',
            },
            follow=True,
        )
        self.assertContains(resp_ok, 'Completed normalized ER schema.')
        self.assertContains(resp_ok, 'https://example.com/er-schema')
        sub = Submission.objects.get(assignment=self.assignment, student=self.student)
        self.assertFalse(sub.is_late)

        # Duplicate submission prevented
        resp_dup = self.client.post(
            submit_url, {'submission_text': 'Second attempt'}, follow=True
        )
        self.assertContains(resp_dup, 'already submitted this assignment')
        self.assertEqual(
            Submission.objects.filter(assignment=self.assignment, student=self.student).count(),
            1,
        )

        # Another student does NOT see first student's submission
        self._login(self.other_student)
        resp_other = self.client.get(detail_url)
        self.assertEqual(resp_other.status_code, 200)
        self.assertNotContains(resp_other, 'Completed normalized ER schema.')
        self.assertContains(resp_other, 'Submit Your Work')

        # Late submission flagged is_late=True
        self._login(self.student)
        self.client.post(
            reverse('assessments:assignment_submit', args=[self.overdue_assignment.pk]),
            {'submission_text': 'Submitting late.'},
        )
        late_sub = Submission.objects.get(
            assignment=self.overdue_assignment, student=self.student
        )
        self.assertTrue(late_sub.is_late)

        # Graded feedback & marks displayed accurately on detail & list
        grade_submission(sub, self.instructor, Decimal('47.50'), feedback='Great 3NF design!')
        resp_graded = self.client.get(detail_url)
        self.assertContains(resp_graded, '47.50 / 50.00')
        self.assertContains(resp_graded, 'Great 3NF design!')
        self.assertContains(resp_graded, 'result-score-badge')

        resp_list_graded = self.client.get(
            reverse('assessments:assignment_list'), {'state': 'graded'}
        )
        self.assertContains(resp_list_graded, 'ER Modeling Project')
        self.assertContains(resp_list_graded, 'Earned 47.50')

    def test_stage5_post_endpoints_enforce_csrf(self):
        attempt = start_quiz_attempt(self.quiz, self.student)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.student)

        self.assertEqual(
            csrf_client.post(reverse('assessments:quiz_start', args=[self.quiz.pk])).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(reverse('assessments:quiz_submit', args=[attempt.pk])).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(
                reverse('assessments:assignment_submit', args=[self.assignment.pk]),
                {'submission_text': 'No CSRF token'},
            ).status_code,
            403,
        )


class QuizServerSideTimerEnforcementTests(AssessmentsBaseTestCase):
    """Comprehensive Stage 5 remediation tests for server-side quiz deadlines."""

    def setUp(self):
        super().setUp()
        now = timezone.now()
        self.quiz.time_limit_minutes = 10
        self.quiz.max_attempts = 1
        self.quiz.available_from = now - timedelta(hours=1)
        self.quiz.available_until = now + timedelta(hours=2)
        self.quiz.save(
            update_fields=[
                'time_limit_minutes',
                'max_attempts',
                'available_from',
                'available_until',
            ]
        )

    def _set_started_at(self, attempt, started_at):
        QuizAttempt.objects.filter(pk=attempt.pk).update(started_at=started_at)
        attempt.refresh_from_db()
        return attempt

    def _login(self, user):
        self.client.force_login(user)

    def test_submission_before_deadline_grades_normally(self):
        attempt = start_quiz_attempt(self.quiz, self.student)
        deadline = get_attempt_deadline(attempt)
        before = deadline - timedelta(seconds=30)

        self.assertFalse(is_attempt_expired(attempt, before))
        self.assertEqual(get_attempt_remaining_seconds(attempt, before), 30)

        record_quiz_response(
            attempt, self.student, self.q1, self.q1_correct, at_time=before
        )
        record_quiz_response(
            attempt, self.student, self.q2, self.q2_correct, at_time=before
        )
        graded = submit_quiz_attempt(attempt, self.student, at_time=before)

        self.assertTrue(graded.is_submitted)
        self.assertEqual(graded.score_obtained, Decimal('5.00'))
        self.assertEqual(graded.percentage, Decimal('100.00'))
        self.assertTrue(graded.passed)
        self.assertEqual(graded.submitted_at, before)

    def test_submission_exactly_at_deadline_is_accepted(self):
        attempt = start_quiz_attempt(self.quiz, self.student)
        deadline = get_attempt_deadline(attempt)

        self.assertFalse(is_attempt_expired(attempt, deadline))
        self.assertEqual(get_attempt_remaining_seconds(attempt, deadline), 0)

        # Cannot finalize prematurely at exact deadline
        with self.assertRaises(ValidationError):
            finalize_expired_attempt(attempt, at_time=deadline)

        record_quiz_response(
            attempt, self.student, self.q1, self.q1_correct, at_time=deadline
        )
        graded = submit_quiz_attempt(attempt, self.student, at_time=deadline)
        self.assertTrue(graded.is_submitted)
        self.assertEqual(graded.score_obtained, Decimal('2.00'))
        self.assertEqual(graded.percentage, Decimal('40.00'))
        self.assertEqual(graded.submitted_at, deadline)

    def test_service_rejects_responses_and_submit_after_deadline(self):
        attempt = start_quiz_attempt(self.quiz, self.student)
        deadline = get_attempt_deadline(attempt)
        after = deadline + timedelta(microseconds=1)

        self.assertTrue(is_attempt_expired(attempt, after))
        self.assertEqual(get_attempt_remaining_seconds(attempt, after), 0)

        with self.assertRaises(ValidationError):
            record_quiz_response(
                attempt, self.student, self.q1, self.q1_correct, at_time=after
            )
        with self.assertRaises(ValidationError):
            submit_quiz_attempt(attempt, self.student, at_time=after)

        attempt.refresh_from_db()
        self.assertFalse(attempt.is_submitted)
        self.assertEqual(QuizResponse.objects.filter(attempt=attempt).count(), 0)

    def test_available_until_caps_time_limit_deadline(self):
        now = timezone.now()
        self.quiz.time_limit_minutes = 60
        self.quiz.available_until = now + timedelta(minutes=5)
        self.quiz.save(update_fields=['time_limit_minutes', 'available_until'])

        attempt = start_quiz_attempt(self.quiz, self.student)
        self.assertEqual(get_attempt_deadline(attempt), self.quiz.available_until)
        self.assertFalse(
            is_attempt_expired(attempt, self.quiz.available_until)
        )
        self.assertTrue(
            is_attempt_expired(
                attempt, self.quiz.available_until + timedelta(seconds=1)
            )
        )

    def test_late_view_submit_ignores_timer_tampering_and_drops_late_answers(self):
        self._login(self.student)
        attempt = start_quiz_attempt(self.quiz, self.student)
        # Backdate started_at by 12 minutes so the 10-minute deadline passed 2m ago
        expired_start = timezone.now() - timedelta(minutes=12)
        self._set_started_at(attempt, expired_start)

        fake_now = timezone.now()
        resp = self.client.post(
            reverse('assessments:quiz_submit', args=[attempt.pk]),
            {
                f'question_{self.q1.pk}': str(self.q1_correct.pk),
                f'question_{self.q2.pk}': str(self.q2_correct.pk),
                # Attempted client-side timer / timestamp manipulation
                'remaining_seconds': '99999',
                'started_at': fake_now.isoformat(),
                'submitted_at': (expired_start + timedelta(minutes=1)).isoformat(),
                'deadline': (fake_now + timedelta(hours=5)).isoformat(),
                'client_time': (expired_start + timedelta(minutes=2)).isoformat(),
                'time_expired': 'false',
            },
            follow=True,
        )
        self.assertRedirects(
            resp, reverse('assessments:quiz_result', args=[attempt.pk])
        )
        self.assertContains(resp, 'Late answers were not accepted')

        attempt.refresh_from_db()
        self.assertTrue(attempt.is_submitted)
        self.assertEqual(attempt.score_obtained, Decimal('0.00'))
        self.assertEqual(attempt.max_score, Decimal('5.00'))
        self.assertEqual(attempt.percentage, Decimal('0.00'))
        self.assertFalse(attempt.passed)
        self.assertEqual(QuizResponse.objects.filter(attempt=attempt).count(), 0)

    def test_incomplete_expired_attempt_grades_only_pre_deadline_responses(self):
        self._login(self.student)
        attempt = start_quiz_attempt(self.quiz, self.student)
        # Student answered Q1 right BEFORE expiration; Q2 never recorded before cutoff
        record_quiz_response(attempt, self.student, self.q1, self.q1_correct)

        # Move started_at past deadline (15 minutes ago)
        self._set_started_at(attempt, timezone.now() - timedelta(minutes=15))

        # Late POST attempts to add Q2 correct answer after deadline
        resp = self.client.post(
            reverse('assessments:quiz_submit', args=[attempt.pk]),
            {f'question_{self.q2.pk}': str(self.q2_correct.pk)},
            follow=True,
        )
        self.assertRedirects(
            resp, reverse('assessments:quiz_result', args=[attempt.pk])
        )

        attempt.refresh_from_db()
        self.assertTrue(attempt.is_submitted)
        # Only Q1 (2 pts) counted; late Q2 answer dropped (2/5 = 40.00%)
        self.assertEqual(attempt.score_obtained, Decimal('2.00'))
        self.assertEqual(attempt.max_score, Decimal('5.00'))
        self.assertEqual(attempt.percentage, Decimal('40.00'))
        self.assertFalse(attempt.passed)
        self.assertEqual(QuizResponse.objects.filter(attempt=attempt).count(), 1)

        # Idempotent finalization & double submit preserve original snapshot
        orig_submitted_at = attempt.submitted_at
        finalize_expired_attempt(attempt)
        attempt.refresh_from_db()
        self.assertEqual(attempt.submitted_at, orig_submitted_at)
        self.assertEqual(attempt.score_obtained, Decimal('2.00'))

        resp_dup = self.client.post(
            reverse('assessments:quiz_submit', args=[attempt.pk])
        )
        self.assertRedirects(
            resp_dup, reverse('assessments:quiz_result', args=[attempt.pk])
        )
        attempt.refresh_from_db()
        self.assertEqual(attempt.submitted_at, orig_submitted_at)

    def test_page_refresh_never_extends_timer_and_auto_finalizes_on_expiry(self):
        self._login(self.student)
        attempt = start_quiz_attempt(self.quiz, self.student)
        take_url = reverse('assessments:quiz_take', args=[attempt.pk])
        result_url = reverse('assessments:quiz_result', args=[attempt.pk])

        t0 = attempt.started_at + timedelta(minutes=2)
        with patch('assessments.views.timezone.now', return_value=t0):
            r1 = self.client.get(take_url)
        self.assertEqual(r1.status_code, 200)
        self.assertNotContains(r1, 'is_correct')
        m1 = re.search(r'data-remaining-seconds="(\d+)"', r1.content.decode())
        self.assertIsNotNone(m1)
        rem1 = int(m1.group(1))
        self.assertEqual(rem1, 480)  # 8 minutes left

        # Refresh 3 minutes later: remaining strictly decreases to 5 minutes
        t1 = attempt.started_at + timedelta(minutes=5)
        with patch('assessments.views.timezone.now', return_value=t1):
            r2 = self.client.get(take_url)
        m2 = re.search(r'data-remaining-seconds="(\d+)"', r2.content.decode())
        self.assertEqual(int(m2.group(1)), 300)
        self.assertLess(int(m2.group(1)), rem1)

        # Refresh after expiry: auto-finalizes & redirects to result
        t2 = attempt.started_at + timedelta(minutes=10, seconds=5)
        with patch('assessments.views.timezone.now', return_value=t2):
            r3 = self.client.get(take_url)
        self.assertRedirects(r3, result_url)
        attempt.refresh_from_db()
        self.assertTrue(attempt.is_submitted)
        self.assertEqual(attempt.score_obtained, Decimal('0.00'))

    def test_expired_attempt_consumes_attempt_limit_and_preserves_privacy(self):
        # max_attempts=1: expiring Attempt #1 blocks starting Attempt #2
        attempt = start_quiz_attempt(self.quiz, self.student)
        self._set_started_at(attempt, timezone.now() - timedelta(minutes=15))

        # Other student STILL cannot access or submit the expired attempt
        self._login(self.other_student)
        self.assertEqual(
            self.client.get(reverse('assessments:quiz_take', args=[attempt.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('assessments:quiz_submit', args=[attempt.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse('assessments:quiz_result', args=[attempt.pk])).status_code,
            403,
        )
        attempt.refresh_from_db()
        self.assertFalse(attempt.is_submitted)

        # Calling start_quiz_attempt commits finalization of Attempt #1 and rejects #2
        with self.assertRaises(ValidationError):
            start_quiz_attempt(self.quiz, self.student)
        attempt.refresh_from_db()
        self.assertTrue(attempt.is_submitted)
        self.assertEqual(
            QuizAttempt.objects.filter(quiz=self.quiz, student=self.student).count(),
            1,
        )

        # quiz_detail & quiz_list show the finalized attempt cleanly
        self._login(self.student)
        resp_detail = self.client.get(
            reverse('assessments:quiz_detail', args=[self.quiz.pk])
        )
        self.assertContains(resp_detail, 'Maximum allowed attempts (1) reached')
        self.assertContains(resp_detail, 'Review')

        resp_list = self.client.get(
            reverse('assessments:quiz_list'), {'state': 'completed'}
        )
        self.assertContains(resp_list, 'SQL Basics Quiz')
