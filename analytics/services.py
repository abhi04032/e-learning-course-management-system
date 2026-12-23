from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Any
from urllib.parse import urlencode

import numpy as np
import pandas as pd
from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import User
from assessments.models import Assignment, Quiz, QuizAttempt, Submission
from courses.models import Course
from enrollments.models import Enrollment, LessonProgress


@dataclass
class AnalyticsFilters:
    date_from: date | None = None
    date_to: date | None = None
    course_id: int | None = None
    instructor_id: int | None = None
    student_id: int | None = None
    assessment_type: str = 'all'
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def as_query_dict(self) -> dict[str, str]:
        data: dict[str, str] = {}
        if self.date_from:
            data['date_from'] = self.date_from.isoformat()
        if self.date_to:
            data['date_to'] = self.date_to.isoformat()
        if self.course_id:
            data['course'] = str(self.course_id)
        if self.instructor_id:
            data['instructor'] = str(self.instructor_id)
        if self.student_id:
            data['student'] = str(self.student_id)
        if self.assessment_type and self.assessment_type != 'all':
            data['assessment_type'] = self.assessment_type
        return data

    def summary_label(self) -> str:
        parts = []
        if self.date_from:
            parts.append(f'From {self.date_from.isoformat()}')
        if self.date_to:
            parts.append(f'To {self.date_to.isoformat()}')
        if self.course_id:
            parts.append(f'Course #{self.course_id}')
        if self.instructor_id:
            parts.append(f'Instructor #{self.instructor_id}')
        if self.student_id:
            parts.append(f'Student #{self.student_id}')
        if self.assessment_type != 'all':
            parts.append(f'Assessment: {self.assessment_type.title()}')
        return ' | '.join(parts) if parts else 'All Time / All Records'


def parse_analytics_filters(params) -> AnalyticsFilters:
    """Safely parse and validate GET filter parameters without raising 500s."""
    filters = AnalyticsFilters()

    def _parse_date(key: str, label: str) -> date | None:
        raw = (params.get(key) or '').strip()
        if not raw:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError:
            filters.errors.append(f'Invalid {label} format (expected YYYY-MM-DD).')
            return None

    def _parse_pos_int(key: str, label: str) -> int | None:
        raw = (params.get(key) or '').strip()
        if not raw:
            return None
        if not raw.isdigit() or int(raw) <= 0:
            filters.errors.append(f'Invalid {label} selection.')
            return None
        return int(raw)

    filters.date_from = _parse_date('date_from', 'start date')
    filters.date_to = _parse_date('date_to', 'end date')
    if filters.date_from and filters.date_to and filters.date_from > filters.date_to:
        filters.errors.append('Start date cannot be later than end date.')

    filters.course_id = _parse_pos_int('course', 'course')
    filters.instructor_id = _parse_pos_int('instructor', 'instructor')
    filters.student_id = _parse_pos_int('student', 'student')

    atype = (params.get('assessment_type') or 'all').strip().lower()
    if atype not in {'all', 'quiz', 'assignment'}:
        filters.errors.append('Invalid assessment type filter.')
        atype = 'all'
    filters.assessment_type = atype

    return filters


def _dt_start(d: date | None):
    if d is None:
        return None
    tz = timezone.get_current_timezone()
    return timezone.make_aware(datetime.combine(d, time.min), tz)


def _dt_end(d: date | None):
    if d is None:
        return None
    tz = timezone.get_current_timezone()
    return timezone.make_aware(datetime.combine(d, time.max), tz)


def safe_round(value: Any, decimals: int = 1) -> float:
    """Safely convert numeric/NaN/None values to a finite rounded Python float."""
    if value is None:
        return 0.0
    try:
        arr = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not np.isfinite(arr):
        return 0.0
    return round(arr, decimals)


def safe_numeric_stats(series_or_values) -> dict[str, float]:
    """Compute NumPy statistical summary safely even for empty or NaN-heavy inputs."""
    if series_or_values is None:
        return {'mean': 0.0, 'median': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0}
    arr = np.asarray(list(series_or_values), dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return {'mean': 0.0, 'median': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0}
    return {
        'mean': round(float(np.mean(arr)), 1),
        'median': round(float(np.median(arr)), 1),
        'min': round(float(np.min(arr)), 1),
        'max': round(float(np.max(arr)), 1),
        'std': round(float(np.std(arr)), 1),
    }


def _to_naive_timestamp(series: pd.Series) -> pd.Series:
    """Convert timezone-aware/mixed datetimes safely for Pandas 3 period grouping."""
    dt = pd.to_datetime(series, errors='coerce', utc=True)
    return dt.dt.tz_convert(None)


def _apply_course_filters(qs, filters: AnalyticsFilters):
    if filters.course_id:
        qs = qs.filter(pk=filters.course_id)
    if filters.instructor_id:
        qs = qs.filter(instructor_id=filters.instructor_id)
    return qs


def _apply_enrollment_filters(qs, filters: AnalyticsFilters):
    if filters.course_id:
        qs = qs.filter(course_id=filters.course_id)
    if filters.instructor_id:
        qs = qs.filter(course__instructor_id=filters.instructor_id)
    if filters.student_id:
        qs = qs.filter(student_id=filters.student_id)
    start_dt = _dt_start(filters.date_from)
    end_dt = _dt_end(filters.date_to)
    if start_dt:
        qs = qs.filter(enrolled_at__gte=start_dt)
    if end_dt:
        qs = qs.filter(enrolled_at__lte=end_dt)
    return qs


def _apply_attempt_filters(qs, filters: AnalyticsFilters):
    if filters.course_id:
        qs = qs.filter(quiz__course_id=filters.course_id)
    if filters.instructor_id:
        qs = qs.filter(quiz__course__instructor_id=filters.instructor_id)
    if filters.student_id:
        qs = qs.filter(student_id=filters.student_id)
    start_dt = _dt_start(filters.date_from)
    end_dt = _dt_end(filters.date_to)
    if start_dt:
        qs = qs.filter(started_at__gte=start_dt)
    if end_dt:
        qs = qs.filter(started_at__lte=end_dt)
    return qs


def _apply_submission_filters(qs, filters: AnalyticsFilters):
    if filters.course_id:
        qs = qs.filter(assignment__course_id=filters.course_id)
    if filters.instructor_id:
        qs = qs.filter(assignment__course__instructor_id=filters.instructor_id)
    if filters.student_id:
        qs = qs.filter(student_id=filters.student_id)
    start_dt = _dt_start(filters.date_from)
    end_dt = _dt_end(filters.date_to)
    if start_dt:
        qs = qs.filter(submitted_at__gte=start_dt)
    if end_dt:
        qs = qs.filter(submitted_at__lte=end_dt)
    return qs


def build_platform_overview(filters: AnalyticsFilters | None = None) -> dict[str, Any]:
    """Compute platform-wide KPI dictionary using ORM + Pandas/NumPy safely."""
    filters = filters or AnalyticsFilters()

    user_stats = User.objects.aggregate(
        total=Count('pk'),
        active=Count('pk', filter=Q(is_active=True)),
        inactive=Count('pk', filter=Q(is_active=False)),
        students=Count('pk', filter=Q(role=User.Role.STUDENT)),
        instructors=Count('pk', filter=Q(role=User.Role.INSTRUCTOR)),
        admins=Count('pk', filter=Q(role=User.Role.ADMIN)),
    )

    courses_qs = _apply_course_filters(Course.objects.all(), filters)
    course_stats = courses_qs.aggregate(
        total=Count('pk'),
        published=Count('pk', filter=Q(status=Course.Status.PUBLISHED)),
        draft=Count('pk', filter=Q(status=Course.Status.DRAFT)),
        archived=Count('pk', filter=Q(status=Course.Status.ARCHIVED)),
    )

    enr_qs = _apply_enrollment_filters(Enrollment.objects.all(), filters)
    enr_vals = list(enr_qs.values('status', 'progress_percent'))
    if enr_vals:
        enr_df = pd.DataFrame(enr_vals)
        enr_df['progress_num'] = pd.to_numeric(enr_df['progress_percent'], errors='coerce')
        total_enrollments = int(len(enr_df))
        completed_enrollments = int((enr_df['status'] == Enrollment.Status.COMPLETED).sum())
        active_enrollments = int((enr_df['status'] == Enrollment.Status.ACTIVE).sum())
        progress_stats = safe_numeric_stats(enr_df['progress_num'])
        completion_rate = safe_round((completed_enrollments / total_enrollments) * 100.0)
    else:
        total_enrollments = 0
        completed_enrollments = 0
        active_enrollments = 0
        progress_stats = safe_numeric_stats([])
        completion_rate = 0.0

    # Quiz stats (respect assessment_type filter cleanly)
    if filters.assessment_type in {'all', 'quiz'}:
        att_qs = _apply_attempt_filters(
            QuizAttempt.objects.filter(submitted_at__isnull=False), filters
        )
        att_vals = list(att_qs.values('percentage', 'passed'))
        if att_vals:
            att_df = pd.DataFrame(att_vals)
            att_df['pct_num'] = pd.to_numeric(att_df['percentage'], errors='coerce')
            quiz_attempts_count = int(len(att_df))
            quiz_stats = safe_numeric_stats(att_df['pct_num'])
            quiz_pass_rate = safe_round((att_df['passed'].astype(bool).sum() / quiz_attempts_count) * 100.0)
        else:
            quiz_attempts_count = 0
            quiz_stats = safe_numeric_stats([])
            quiz_pass_rate = 0.0
    else:
        quiz_attempts_count = 0
        quiz_stats = safe_numeric_stats([])
        quiz_pass_rate = 0.0

    # Assignment stats
    if filters.assessment_type in {'all', 'assignment'}:
        sub_qs = _apply_submission_filters(Submission.objects.all(), filters)
        sub_stats = sub_qs.aggregate(
            total=Count('pk'),
            pending=Count(
                'pk',
                filter=Q(
                    status__in=(
                        Submission.Status.SUBMITTED,
                        Submission.Status.RESUBMIT_REQ,
                    )
                ),
            ),
            graded=Count('pk', filter=Q(status=Submission.Status.GRADED)),
        )
        total_submissions = sub_stats['total'] or 0
        pending_submissions = sub_stats['pending'] or 0
        graded_submissions = sub_stats['graded'] or 0
    else:
        total_submissions = 0
        pending_submissions = 0
        graded_submissions = 0

    total_quizzes = Quiz.objects.filter(course__in=courses_qs).count()
    total_assignments = Assignment.objects.filter(course__in=courses_qs).count()

    return {
        'total_users': user_stats['total'] or 0,
        'active_users': user_stats['active'] or 0,
        'inactive_users': user_stats['inactive'] or 0,
        'total_students': user_stats['students'] or 0,
        'total_instructors': user_stats['instructors'] or 0,
        'total_admins': user_stats['admins'] or 0,
        'total_courses': course_stats['total'] or 0,
        'published_courses': course_stats['published'] or 0,
        'draft_courses': course_stats['draft'] or 0,
        'archived_courses': course_stats['archived'] or 0,
        'total_enrollments': total_enrollments,
        'active_enrollments': active_enrollments,
        'completed_enrollments': completed_enrollments,
        'completion_rate': completion_rate,
        'avg_progress': progress_stats['mean'],
        'median_progress': progress_stats['median'],
        'total_quizzes': total_quizzes,
        'quiz_attempts_count': quiz_attempts_count,
        'avg_quiz_score': quiz_stats['mean'],
        'quiz_pass_rate': quiz_pass_rate,
        'total_assignments': total_assignments,
        'total_submissions': total_submissions,
        'pending_submissions': pending_submissions,
        'graded_submissions': graded_submissions,
    }


def build_enrollment_trends_df(filters: AnalyticsFilters | None = None) -> pd.DataFrame:
    """Group enrollments by calendar month using Pandas Period aggregation."""
    filters = filters or AnalyticsFilters()
    rows = list(
        _apply_enrollment_filters(Enrollment.objects.all(), filters).values(
            'enrolled_at', 'status', 'progress_percent'
        )
    )
    cols = ['Month', 'Enrollments', 'Completed', 'Avg Progress (%)']
    if not rows:
        return pd.DataFrame(columns=cols)

    df = pd.DataFrame(rows)
    df['dt'] = _to_naive_timestamp(df['enrolled_at'])
    df = df.dropna(subset=['dt'])
    if df.empty:
        return pd.DataFrame(columns=cols)

    df['Month'] = df['dt'].dt.to_period('M').astype(str)
    df['is_completed'] = (df['status'] == Enrollment.Status.COMPLETED).astype(int)
    df['progress_num'] = pd.to_numeric(df['progress_percent'], errors='coerce').fillna(0.0)

    grouped = (
        df.groupby('Month', as_index=False)
        .agg(
            Enrollments=('progress_num', 'size'),
            Completed=('is_completed', 'sum'),
            avg_prog=('progress_num', 'mean'),
        )
        .sort_values('Month')
    )
    grouped['Avg Progress (%)'] = grouped['avg_prog'].map(lambda v: safe_round(v, 1))
    return grouped[cols]


def build_course_analytics_df(filters: AnalyticsFilters | None = None) -> pd.DataFrame:
    """Build per-course analytics DataFrame using ORM retrieval + Pandas/NumPy grouping."""
    filters = filters or AnalyticsFilters()
    cols = [
        'Course Code',
        'Course Title',
        'Instructor',
        'Category',
        'Status',
        'Enrollments',
        'Completions',
        'Completion Rate (%)',
        'Avg Progress (%)',
        'Median Progress (%)',
        'Quiz Attempts',
        'Avg Quiz Score (%)',
        'Assignment Submissions',
    ]

    courses = list(
        _apply_course_filters(
            Course.objects.select_related('category', 'instructor'), filters
        ).order_by('course_code')
    )
    if not courses:
        return pd.DataFrame(columns=cols)

    course_ids = [c.pk for c in courses]
    base_df = pd.DataFrame(
        [
            {
                'course_id': c.pk,
                'Course Code': c.course_code,
                'Course Title': c.title,
                'Instructor': c.instructor.get_full_name() or c.instructor.username,
                'Category': c.category.name,
                'Status': c.get_status_display(),
            }
            for c in courses
        ]
    )

    enr_rows = list(
        _apply_enrollment_filters(
            Enrollment.objects.filter(course_id__in=course_ids), filters
        ).values('course_id', 'status', 'progress_percent')
    )
    if enr_rows:
        edf = pd.DataFrame(enr_rows)
        edf['progress_num'] = pd.to_numeric(edf['progress_percent'], errors='coerce').fillna(0.0)
        edf['is_comp'] = (edf['status'] == Enrollment.Status.COMPLETED).astype(int)
        enr_agg = edf.groupby('course_id', as_index=False).agg(
            Enrollments=('progress_num', 'size'),
            Completions=('is_comp', 'sum'),
            avg_prog=('progress_num', 'mean'),
            med_prog=('progress_num', 'median'),
        )
    else:
        enr_agg = pd.DataFrame(
            columns=['course_id', 'Enrollments', 'Completions', 'avg_prog', 'med_prog']
        )

    att_rows = list(
        _apply_attempt_filters(
            QuizAttempt.objects.filter(
                quiz__course_id__in=course_ids, submitted_at__isnull=False
            ),
            filters,
        ).values('quiz__course_id', 'percentage')
    )
    if att_rows:
        adf = pd.DataFrame(att_rows).rename(columns={'quiz__course_id': 'course_id'})
        adf['pct_num'] = pd.to_numeric(adf['percentage'], errors='coerce').fillna(0.0)
        att_agg = adf.groupby('course_id', as_index=False).agg(
            **{
                'Quiz Attempts': ('pct_num', 'size'),
                'avg_quiz': ('pct_num', 'mean'),
            }
        )
    else:
        att_agg = pd.DataFrame(columns=['course_id', 'Quiz Attempts', 'avg_quiz'])

    sub_rows = list(
        _apply_submission_filters(
            Submission.objects.filter(assignment__course_id__in=course_ids), filters
        ).values('assignment__course_id')
    )
    if sub_rows:
        sdf = pd.DataFrame(sub_rows).rename(columns={'assignment__course_id': 'course_id'})
        sub_agg = sdf.groupby('course_id', as_index=False).agg(
            **{'Assignment Submissions': ('course_id', 'size')}
        )
    else:
        sub_agg = pd.DataFrame(columns=['course_id', 'Assignment Submissions'])

    merged = (
        base_df.merge(enr_agg, on='course_id', how='left')
        .merge(att_agg, on='course_id', how='left')
        .merge(sub_agg, on='course_id', how='left')
    )

    merged['Enrollments'] = merged['Enrollments'].fillna(0).astype(int)
    merged['Completions'] = merged['Completions'].fillna(0).astype(int)
    merged['Quiz Attempts'] = merged['Quiz Attempts'].fillna(0).astype(int)
    merged['Assignment Submissions'] = merged['Assignment Submissions'].fillna(0).astype(int)

    # Vectorized NumPy safe division for completion rate
    enroll_arr = merged['Enrollments'].to_numpy(dtype=float)
    comp_arr = merged['Completions'].to_numpy(dtype=float)
    rate_arr = np.where(enroll_arr > 0, (comp_arr / np.where(enroll_arr > 0, enroll_arr, 1.0)) * 100.0, 0.0)
    merged['Completion Rate (%)'] = np.round(rate_arr, 1)
    merged['Avg Progress (%)'] = merged['avg_prog'].map(lambda v: safe_round(v, 1))
    merged['Median Progress (%)'] = merged['med_prog'].map(lambda v: safe_round(v, 1))
    merged['Avg Quiz Score (%)'] = merged['avg_quiz'].map(lambda v: safe_round(v, 1))

    return merged[cols].sort_values(
        by=['Enrollments', 'Course Code'], ascending=[False, True]
    ).reset_index(drop=True)


def build_student_performance_df(filters: AnalyticsFilters | None = None) -> pd.DataFrame:
    """Build per-student performance DataFrame using Pandas groupby & NumPy vectorization."""
    filters = filters or AnalyticsFilters()
    cols = [
        'Student ID',
        'Student Name',
        'Email',
        'Enrolled Courses',
        'Completed Courses',
        'Avg Progress (%)',
        'Lessons Completed',
        'Quiz Attempts',
        'Avg Quiz Score (%)',
        'Best Quiz Score (%)',
        'Quiz Pass Rate (%)',
        'Assignment Submissions',
        'Graded Submissions',
        'Avg Assignment Score (%)',
    ]

    students_qs = User.objects.filter(role=User.Role.STUDENT).order_by('pk')
    if filters.student_id:
        students_qs = students_qs.filter(pk=filters.student_id)
    students = list(students_qs)
    if not students:
        return pd.DataFrame(columns=cols)

    student_ids = [s.pk for s in students]
    base_df = pd.DataFrame(
        [
            {
                'student_id': s.pk,
                'Student ID': s.pk,
                'Student Name': s.get_full_name() or s.username,
                'Email': s.email,
            }
            for s in students
        ]
    )

    enr_rows = list(
        _apply_enrollment_filters(
            Enrollment.objects.filter(student_id__in=student_ids), filters
        ).values('student_id', 'status', 'progress_percent')
    )
    if enr_rows:
        edf = pd.DataFrame(enr_rows)
        edf['progress_num'] = pd.to_numeric(edf['progress_percent'], errors='coerce').fillna(0.0)
        edf['is_comp'] = (edf['status'] == Enrollment.Status.COMPLETED).astype(int)
        enr_agg = edf.groupby('student_id', as_index=False).agg(
            **{
                'Enrolled Courses': ('progress_num', 'size'),
                'Completed Courses': ('is_comp', 'sum'),
                'avg_prog': ('progress_num', 'mean'),
            }
        )
    else:
        enr_agg = pd.DataFrame(
            columns=['student_id', 'Enrolled Courses', 'Completed Courses', 'avg_prog']
        )

    lp_qs = LessonProgress.objects.filter(
        enrollment__student_id__in=student_ids, is_completed=True
    )
    if filters.course_id:
        lp_qs = lp_qs.filter(enrollment__course_id=filters.course_id)
    if filters.instructor_id:
        lp_qs = lp_qs.filter(enrollment__course__instructor_id=filters.instructor_id)
    lp_rows = list(lp_qs.values('enrollment__student_id'))
    if lp_rows:
        ldf = pd.DataFrame(lp_rows).rename(columns={'enrollment__student_id': 'student_id'})
        lp_agg = ldf.groupby('student_id', as_index=False).agg(
            **{'Lessons Completed': ('student_id', 'size')}
        )
    else:
        lp_agg = pd.DataFrame(columns=['student_id', 'Lessons Completed'])

    att_rows = list(
        _apply_attempt_filters(
            QuizAttempt.objects.filter(
                student_id__in=student_ids, submitted_at__isnull=False
            ),
            filters,
        ).values('student_id', 'percentage', 'passed')
    )
    if att_rows:
        adf = pd.DataFrame(att_rows)
        adf['pct_num'] = pd.to_numeric(adf['percentage'], errors='coerce').fillna(0.0)
        adf['pass_int'] = adf['passed'].astype(bool).astype(int)
        att_agg = adf.groupby('student_id', as_index=False).agg(
            **{
                'Quiz Attempts': ('pct_num', 'size'),
                'avg_quiz': ('pct_num', 'mean'),
                'best_quiz': ('pct_num', 'max'),
                'pass_sum': ('pass_int', 'sum'),
            }
        )
    else:
        att_agg = pd.DataFrame(
            columns=['student_id', 'Quiz Attempts', 'avg_quiz', 'best_quiz', 'pass_sum']
        )

    sub_rows = list(
        _apply_submission_filters(
            Submission.objects.filter(student_id__in=student_ids), filters
        ).values('student_id', 'status', 'marks_obtained', 'assignment__max_marks')
    )
    if sub_rows:
        sdf = pd.DataFrame(sub_rows)
        sdf['is_graded'] = (sdf['status'] == Submission.Status.GRADED).astype(int)
        marks_arr = pd.to_numeric(sdf['marks_obtained'], errors='coerce').to_numpy(dtype=float)
        max_arr = pd.to_numeric(sdf['assignment__max_marks'], errors='coerce').to_numpy(dtype=float)
        valid_mask = np.isfinite(marks_arr) & np.isfinite(max_arr) & (max_arr > 0)
        sdf['score_pct'] = np.where(
            valid_mask,
            (np.where(valid_mask, marks_arr, 0.0) / np.where(valid_mask, max_arr, 1.0)) * 100.0,
            np.nan,
        )
        sub_agg = sdf.groupby('student_id', as_index=False).agg(
            **{
                'Assignment Submissions': ('status', 'size'),
                'Graded Submissions': ('is_graded', 'sum'),
                'avg_asg_pct': ('score_pct', 'mean'),
            }
        )
    else:
        sub_agg = pd.DataFrame(
            columns=[
                'student_id',
                'Assignment Submissions',
                'Graded Submissions',
                'avg_asg_pct',
            ]
        )

    merged = (
        base_df.merge(enr_agg, on='student_id', how='left')
        .merge(lp_agg, on='student_id', how='left')
        .merge(att_agg, on='student_id', how='left')
        .merge(sub_agg, on='student_id', how='left')
    )

    for int_col in (
        'Enrolled Courses',
        'Completed Courses',
        'Lessons Completed',
        'Quiz Attempts',
        'Assignment Submissions',
        'Graded Submissions',
    ):
        merged[int_col] = merged[int_col].fillna(0).astype(int)

    attempts_arr = merged['Quiz Attempts'].to_numpy(dtype=float)
    pass_arr = merged['pass_sum'].fillna(0).to_numpy(dtype=float)
    pass_rate_arr = np.where(
        attempts_arr > 0,
        (pass_arr / np.where(attempts_arr > 0, attempts_arr, 1.0)) * 100.0,
        0.0,
    )

    merged['Avg Progress (%)'] = merged['avg_prog'].map(lambda v: safe_round(v, 1))
    merged['Avg Quiz Score (%)'] = merged['avg_quiz'].map(lambda v: safe_round(v, 1))
    merged['Best Quiz Score (%)'] = merged['best_quiz'].map(lambda v: safe_round(v, 1))
    merged['Quiz Pass Rate (%)'] = np.round(pass_rate_arr, 1)
    merged['Avg Assignment Score (%)'] = merged['avg_asg_pct'].map(lambda v: safe_round(v, 1))

    # When course/instructor/date filters are active, include only matching students
    if any([filters.course_id, filters.instructor_id, filters.date_from, filters.date_to]):
        active_mask = (
            (merged['Enrolled Courses'] > 0)
            | (merged['Quiz Attempts'] > 0)
            | (merged['Assignment Submissions'] > 0)
        )
        merged = merged[active_mask]

    return merged[cols].sort_values(
        by=['Avg Progress (%)', 'Student Name'], ascending=[False, True]
    ).reset_index(drop=True)


def build_instructor_analytics_df(filters: AnalyticsFilters | None = None) -> pd.DataFrame:
    """Build per-instructor performance summary using Pandas groupby & NumPy."""
    filters = filters or AnalyticsFilters()
    cols = [
        'Instructor ID',
        'Instructor Name',
        'Email',
        'Total Courses',
        'Published Courses',
        'Draft Courses',
        'Total Enrollments',
        'Unique Students',
        'Avg Progress (%)',
        'Quiz Attempts',
        'Assignment Submissions',
    ]

    inst_qs = User.objects.filter(role=User.Role.INSTRUCTOR).order_by('pk')
    if filters.instructor_id:
        inst_qs = inst_qs.filter(pk=filters.instructor_id)
    instructors = list(inst_qs)
    if not instructors:
        return pd.DataFrame(columns=cols)

    inst_ids = [i.pk for i in instructors]
    base_df = pd.DataFrame(
        [
            {
                'instructor_id': i.pk,
                'Instructor ID': i.pk,
                'Instructor Name': i.get_full_name() or i.username,
                'Email': i.email,
            }
            for i in instructors
        ]
    )

    courses_qs = _apply_course_filters(
        Course.objects.filter(instructor_id__in=inst_ids), filters
    )
    c_rows = list(courses_qs.values('instructor_id', 'status'))
    if c_rows:
        cdf = pd.DataFrame(c_rows)
        cdf['is_pub'] = (cdf['status'] == Course.Status.PUBLISHED).astype(int)
        cdf['is_draft'] = (cdf['status'] == Course.Status.DRAFT).astype(int)
        c_agg = cdf.groupby('instructor_id', as_index=False).agg(
            **{
                'Total Courses': ('status', 'size'),
                'Published Courses': ('is_pub', 'sum'),
                'Draft Courses': ('is_draft', 'sum'),
            }
        )
    else:
        c_agg = pd.DataFrame(
            columns=['instructor_id', 'Total Courses', 'Published Courses', 'Draft Courses']
        )

    enr_rows = list(
        _apply_enrollment_filters(
            Enrollment.objects.filter(course__instructor_id__in=inst_ids), filters
        ).values('course__instructor_id', 'student_id', 'progress_percent')
    )
    if enr_rows:
        edf = pd.DataFrame(enr_rows).rename(columns={'course__instructor_id': 'instructor_id'})
        edf['progress_num'] = pd.to_numeric(edf['progress_percent'], errors='coerce').fillna(0.0)
        enr_agg = edf.groupby('instructor_id', as_index=False).agg(
            **{
                'Total Enrollments': ('progress_num', 'size'),
                'Unique Students': ('student_id', 'nunique'),
                'avg_prog': ('progress_num', 'mean'),
            }
        )
    else:
        enr_agg = pd.DataFrame(
            columns=['instructor_id', 'Total Enrollments', 'Unique Students', 'avg_prog']
        )

    att_rows = list(
        _apply_attempt_filters(
            QuizAttempt.objects.filter(
                quiz__course__instructor_id__in=inst_ids, submitted_at__isnull=False
            ),
            filters,
        ).values('quiz__course__instructor_id')
    )
    if att_rows:
        adf = pd.DataFrame(att_rows).rename(columns={'quiz__course__instructor_id': 'instructor_id'})
        att_agg = adf.groupby('instructor_id', as_index=False).agg(
            **{'Quiz Attempts': ('instructor_id', 'size')}
        )
    else:
        att_agg = pd.DataFrame(columns=['instructor_id', 'Quiz Attempts'])

    sub_rows = list(
        _apply_submission_filters(
            Submission.objects.filter(assignment__course__instructor_id__in=inst_ids),
            filters,
        ).values('assignment__course__instructor_id')
    )
    if sub_rows:
        sdf = pd.DataFrame(sub_rows).rename(columns={'assignment__course__instructor_id': 'instructor_id'})
        sub_agg = sdf.groupby('instructor_id', as_index=False).agg(
            **{'Assignment Submissions': ('instructor_id', 'size')}
        )
    else:
        sub_agg = pd.DataFrame(columns=['instructor_id', 'Assignment Submissions'])

    merged = (
        base_df.merge(c_agg, on='instructor_id', how='left')
        .merge(enr_agg, on='instructor_id', how='left')
        .merge(att_agg, on='instructor_id', how='left')
        .merge(sub_agg, on='instructor_id', how='left')
    )

    for int_col in (
        'Total Courses',
        'Published Courses',
        'Draft Courses',
        'Total Enrollments',
        'Unique Students',
        'Quiz Attempts',
        'Assignment Submissions',
    ):
        merged[int_col] = merged[int_col].fillna(0).astype(int)

    merged['Avg Progress (%)'] = merged['avg_prog'].map(lambda v: safe_round(v, 1))
    return merged[cols].sort_values(
        by=['Total Enrollments', 'Total Courses', 'Instructor Name'],
        ascending=[False, False, True],
    ).reset_index(drop=True)


def build_assessment_analytics(filters: AnalyticsFilters | None = None) -> dict[str, Any]:
    """Return summary metrics + Pandas DataFrames for Quizzes, Attempts, Assignments & Submissions."""
    filters = filters or AnalyticsFilters()

    courses_qs = _apply_course_filters(Course.objects.all(), filters)

    # Quizzes summary
    quiz_cols = [
        'Quiz ID',
        'Quiz Title',
        'Course Code',
        'Questions',
        'Pass Threshold (%)',
        'Status',
        'Attempts',
        'Avg Score (%)',
        'Pass Rate (%)',
    ]
    quizzes = list(
        Quiz.objects.filter(course__in=courses_qs)
        .select_related('course')
        .annotate(question_count=Count('questions', distinct=True))
        .order_by('course__course_code', 'title')
    )
    att_rows = list(
        _apply_attempt_filters(
            QuizAttempt.objects.filter(submitted_at__isnull=False).select_related(
                'student', 'quiz', 'quiz__course'
            ),
            filters,
        ).order_by('-submitted_at')
    ) if filters.assessment_type in {'all', 'quiz'} else []

    att_df_raw = pd.DataFrame(
        [
            {
                'quiz_id': a.quiz_id,
                'Attempt ID': a.pk,
                'Quiz Title': a.quiz.title,
                'Course Code': a.quiz.course.course_code,
                'Student Name': a.student.get_full_name() or a.student.username,
                'Student Email': a.student.email,
                'Attempt #': a.attempt_number,
                'Score Obtained': float(a.score_obtained),
                'Max Score': float(a.max_score),
                'Percentage (%)': float(a.percentage),
                'Passed': 'Yes' if a.passed else 'No',
                'Submitted At': timezone.localtime(a.submitted_at).replace(tzinfo=None)
                if a.submitted_at
                else None,
                'passed_bool': bool(a.passed),
            }
            for a in att_rows
        ]
    )

    if not att_df_raw.empty:
        q_agg = att_df_raw.groupby('quiz_id', as_index=False).agg(
            Attempts=('Attempt ID', 'size'),
            avg_score=('Percentage (%)', 'mean'),
            pass_sum=('passed_bool', 'sum'),
        )
        attempt_cols = [
            'Attempt ID',
            'Quiz Title',
            'Course Code',
            'Student Name',
            'Student Email',
            'Attempt #',
            'Score Obtained',
            'Max Score',
            'Percentage (%)',
            'Passed',
            'Submitted At',
        ]
        quiz_attempts_df = att_df_raw[attempt_cols]
    else:
        q_agg = pd.DataFrame(columns=['quiz_id', 'Attempts', 'avg_score', 'pass_sum'])
        quiz_attempts_df = pd.DataFrame(
            columns=[
                'Attempt ID',
                'Quiz Title',
                'Course Code',
                'Student Name',
                'Student Email',
                'Attempt #',
                'Score Obtained',
                'Max Score',
                'Percentage (%)',
                'Passed',
                'Submitted At',
            ]
        )

    if quizzes and filters.assessment_type in {'all', 'quiz'}:
        q_base = pd.DataFrame(
            [
                {
                    'quiz_id': q.pk,
                    'Quiz ID': q.pk,
                    'Quiz Title': q.title,
                    'Course Code': q.course.course_code,
                    'Questions': q.question_count,
                    'Pass Threshold (%)': float(q.pass_percent),
                    'Status': 'Published' if q.is_published else 'Draft',
                }
                for q in quizzes
            ]
        )
        q_merged = q_base.merge(q_agg, on='quiz_id', how='left')
        q_merged['Attempts'] = q_merged['Attempts'].fillna(0).astype(int)
        a_arr = q_merged['Attempts'].to_numpy(dtype=float)
        p_arr = q_merged['pass_sum'].fillna(0).to_numpy(dtype=float)
        q_merged['Pass Rate (%)'] = np.round(
            np.where(a_arr > 0, (p_arr / np.where(a_arr > 0, a_arr, 1.0)) * 100.0, 0.0),
            1,
        )
        q_merged['Avg Score (%)'] = q_merged['avg_score'].map(lambda v: safe_round(v, 1))
        quizzes_df = q_merged[quiz_cols]
    else:
        quizzes_df = pd.DataFrame(columns=quiz_cols)

    # Assignments summary
    asg_cols = [
        'Assignment ID',
        'Assignment Title',
        'Course Code',
        'Max Marks',
        'Due Date',
        'Status',
        'Submissions',
        'Pending',
        'Graded',
        'Avg Marks',
    ]
    assignments = list(
        Assignment.objects.filter(course__in=courses_qs)
        .select_related('course')
        .order_by('course__course_code', 'title')
    )
    sub_rows = list(
        _apply_submission_filters(
            Submission.objects.select_related(
                'student', 'assignment', 'assignment__course', 'graded_by'
            ),
            filters,
        ).order_by('-submitted_at')
    ) if filters.assessment_type in {'all', 'assignment'} else []

    sub_df_raw = pd.DataFrame(
        [
            {
                'assignment_id': s.assignment_id,
                'Submission ID': s.pk,
                'Assignment Title': s.assignment.title,
                'Course Code': s.assignment.course.course_code,
                'Student Name': s.student.get_full_name() or s.student.username,
                'Student Email': s.student.email,
                'Submitted At': timezone.localtime(s.submitted_at).replace(tzinfo=None)
                if s.submitted_at
                else None,
                'Late': 'Yes' if s.is_late else 'No',
                'Status': s.get_status_display(),
                'Marks Obtained': float(s.marks_obtained) if s.marks_obtained is not None else np.nan,
                'Max Marks': float(s.assignment.max_marks),
                'Graded By': (
                    (s.graded_by.get_full_name() or s.graded_by.username)
                    if s.graded_by
                    else ''
                ),
                'is_pending': int(s.status in (Submission.Status.SUBMITTED, Submission.Status.RESUBMIT_REQ)),
                'is_graded': int(s.status == Submission.Status.GRADED),
            }
            for s in sub_rows
        ]
    )

    if not sub_df_raw.empty:
        s_agg = sub_df_raw.groupby('assignment_id', as_index=False).agg(
            Submissions=('Submission ID', 'size'),
            Pending=('is_pending', 'sum'),
            Graded=('is_graded', 'sum'),
            avg_marks=('Marks Obtained', 'mean'),
        )
        sub_cols = [
            'Submission ID',
            'Assignment Title',
            'Course Code',
            'Student Name',
            'Student Email',
            'Submitted At',
            'Late',
            'Status',
            'Marks Obtained',
            'Max Marks',
            'Graded By',
        ]
        submissions_df = sub_df_raw[sub_cols]
    else:
        s_agg = pd.DataFrame(
            columns=['assignment_id', 'Submissions', 'Pending', 'Graded', 'avg_marks']
        )
        submissions_df = pd.DataFrame(
            columns=[
                'Submission ID',
                'Assignment Title',
                'Course Code',
                'Student Name',
                'Student Email',
                'Submitted At',
                'Late',
                'Status',
                'Marks Obtained',
                'Max Marks',
                'Graded By',
            ]
        )

    if assignments and filters.assessment_type in {'all', 'assignment'}:
        a_base = pd.DataFrame(
            [
                {
                    'assignment_id': a.pk,
                    'Assignment ID': a.pk,
                    'Assignment Title': a.title,
                    'Course Code': a.course.course_code,
                    'Max Marks': float(a.max_marks),
                    'Due Date': timezone.localtime(a.due_date).replace(tzinfo=None)
                    if a.due_date
                    else None,
                    'Status': 'Published' if a.is_published else 'Draft',
                }
                for a in assignments
            ]
        )
        a_merged = a_base.merge(s_agg, on='assignment_id', how='left')
        a_merged['Submissions'] = a_merged['Submissions'].fillna(0).astype(int)
        a_merged['Pending'] = a_merged['Pending'].fillna(0).astype(int)
        a_merged['Graded'] = a_merged['Graded'].fillna(0).astype(int)
        a_merged['Avg Marks'] = a_merged['avg_marks'].map(lambda v: safe_round(v, 2))
        assignments_df = a_merged[asg_cols]
    else:
        assignments_df = pd.DataFrame(columns=asg_cols)

    return {
        'quizzes_df': quizzes_df,
        'quiz_attempts_df': quiz_attempts_df,
        'assignments_df': assignments_df,
        'submissions_df': submissions_df,
    }


def build_analytics_context(filters: AnalyticsFilters) -> dict[str, Any]:
    """Assemble full dashboard context for the Admin Analytics Dashboard."""
    overview = build_platform_overview(filters)
    trends_df = build_enrollment_trends_df(filters)
    course_df = build_course_analytics_df(filters)
    student_df = build_student_performance_df(filters)
    instructor_df = build_instructor_analytics_df(filters)
    assessment_data = build_assessment_analytics(filters)

    # Bar heights for enrollment trends
    trend_records = []
    if not trends_df.empty:
        max_e = max(float(trends_df['Enrollments'].max()), 1.0)
        for row in trends_df.to_dict(orient='records'):
            row['bar_pct'] = round((row['Enrollments'] / max_e) * 100.0, 1)
            trend_records.append(row)

    # Most & least enrolled course lists
    course_records = course_df.to_dict(orient='records')
    max_course_enr = max([r['Enrollments'] for r in course_records] or [1]) or 1
    for r in course_records:
        r['bar_pct'] = round((r['Enrollments'] / max_course_enr) * 100.0, 1) if r['Enrollments'] else 0.0

    least_enrolled = sorted(
        course_records, key=lambda r: (r['Enrollments'], r['Course Code'])
    )[:5]

    return {
        'filters': filters,
        'query_string': urlencode(filters.as_query_dict()),
        'overview': overview,
        'trend_records': trend_records,
        'most_enrolled': course_records[:6],
        'least_enrolled': least_enrolled,
        'student_records': student_df.head(15).to_dict(orient='records'),
        'student_stats': safe_numeric_stats(student_df['Avg Progress (%)']) if not student_df.empty else safe_numeric_stats([]),
        'instructor_records': instructor_df.head(15).to_dict(orient='records'),
        'quiz_records': assessment_data['quizzes_df'].head(10).to_dict(orient='records'),
        'assignment_records': assessment_data['assignments_df'].head(10).to_dict(orient='records'),
        'courses': Course.objects.order_by('course_code'),
        'instructors': User.objects.filter(role=User.Role.INSTRUCTOR).order_by('first_name', 'username'),
        'students': User.objects.filter(role=User.Role.STUDENT).order_by('first_name', 'username'),
    }
