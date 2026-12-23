from datetime import date, datetime
from decimal import Decimal
import io
import re
from typing import Any

import numpy as np
import pandas as pd
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from analytics.services import (
    AnalyticsFilters,
    build_assessment_analytics,
    build_course_analytics_df,
    build_enrollment_trends_df,
    build_instructor_analytics_df,
    build_platform_overview,
    build_student_performance_df,
    safe_numeric_stats,
)

# Lumina LMS Brand Palette
NAVY_FILL = PatternFill(start_color='14213D', end_color='14213D', fill_type='solid')
BLUE_FILL = PatternFill(start_color='3B82F6', end_color='3B82F6', fill_type='solid')
TEAL_FILL = PatternFill(start_color='14B8A6', end_color='14B8A6', fill_type='solid')
ZEBRA_FILL = PatternFill(start_color='F8FAFC', end_color='F8FAFC', fill_type='solid')
META_FILL = PatternFill(start_color='EDF0FF', end_color='EDF0FF', fill_type='solid')
WHITE_FILL = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')

THIN_SIDE = Side(style='thin', color='E2E8F0')
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

TITLE_FONT = Font(name='Calibri', size=15, bold=True, color='FFFFFF')
META_FONT = Font(name='Calibri', size=10, italic=True, color='14213D')
HEADER_FONT = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
BODY_FONT = Font(name='Calibri', size=10, color='0F172A')
BOLD_FONT = Font(name='Calibri', size=10, bold=True, color='14213D')

FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def sanitize_excel_value(value: Any) -> Any:
    """
    Prevent Excel/Spreadsheet formula injection (CSV/XLSX CWE-1236).

    Untrusted string values starting with `=`, `+`, `-`, `@`, `\\t`, or `\\r`
    (even after leading whitespace) are prefixed with a single quote so Excel
    renders them strictly as literal text. Numeric types remain genuine numbers.
    """
    if value is None:
        return ''
    if isinstance(value, (bool,)):
        return 'Yes' if value else 'No'
    if isinstance(value, (int, float, np.integer, np.floating)):
        fval = float(value)
        if not np.isfinite(fval):
            return ''
        return int(value) if isinstance(value, (int, np.integer)) else fval
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return ''
        return value.to_pydatetime().replace(tzinfo=None)

    text = str(value)
    stripped = text.lstrip()
    if text.startswith(FORMULA_PREFIXES) or stripped.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def safe_filename(slug: str) -> str:
    """Generate a safe ASCII timestamped `.xlsx` download filename."""
    clean = re.sub(r'[^a-zA-Z0-9_-]+', '_', slug).strip('_') or 'lumina_report'
    stamp = timezone.localtime(timezone.now()).strftime('%Y%m%d_%H%M%S')
    return f'lumina_{clean}_{stamp}.xlsx'


def _write_banner(ws, title: str, filters: AnalyticsFilters, num_cols: int) -> int:
    """Write Lumina navy title banner and metadata row; return next row index."""
    end_col = max(num_cols, 2)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)
    t_cell = ws.cell(row=1, column=1, value=sanitize_excel_value(title))
    t_cell.font = TITLE_FONT
    t_cell.fill = NAVY_FILL
    t_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
    ws.row_dimensions[1].height = 30

    generated_at = timezone.localtime(timezone.now()).strftime('%Y-%m-%d %H:%M:%S %Z')
    meta_text = f'Generated: {generated_at}  |  Filters: {filters.summary_label()}'
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=end_col)
    m_cell = ws.cell(row=2, column=1, value=sanitize_excel_value(meta_text))
    m_cell.font = META_FONT
    m_cell.fill = META_FILL
    m_cell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
    ws.row_dimensions[2].height = 20
    return 4


def _infer_number_format(col_name: str, value: Any) -> str | None:
    if isinstance(value, datetime):
        return 'yyyy-mm-dd hh:mm'
    if isinstance(value, date):
        return 'yyyy-mm-dd'
    if isinstance(value, (int, float)):
        lower = col_name.lower()
        if '%' in col_name or 'rate' in lower:
            return '0.0'
        if 'score' in lower or 'marks' in lower or 'progress' in lower:
            return '0.00'
        return '#,##0'
    return None


def _auto_fit_columns(ws, num_cols: int) -> None:
    for col_idx in range(1, num_cols + 1):
        col_letter = get_column_letter(col_idx)
        max_len = 12
        for row in ws.iter_rows(min_row=3, max_row=ws.max_row, min_col=col_idx, max_col=col_idx):
            cell = row[0]
            if cell.value is not None:
                length = len(str(cell.value))
                if length > max_len:
                    max_len = length
        ws.column_dimensions[col_letter].width = min(max_len + 4, 48)


def _write_dataframe_sheet(
    wb: Workbook,
    sheet_name: str,
    title: str,
    df: pd.DataFrame,
    filters: AnalyticsFilters,
    first_sheet: bool = False,
):
    ws = wb.active if first_sheet else wb.create_sheet()
    ws.title = sheet_name[:31]
    ws.views.sheetView[0].showGridLines = True

    columns = list(df.columns) if len(df.columns) else ['Notice']
    header_row = _write_banner(ws, title, filters, len(columns))

    # Header row
    for c_idx, col_name in enumerate(columns, start=1):
        cell = ws.cell(row=header_row, column=c_idx, value=sanitize_excel_value(col_name))
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.border = CELL_BORDER
        cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
    ws.row_dimensions[header_row].height = 24

    # Data rows (or clean empty-dataset row)
    if df.empty:
        ws.merge_cells(
            start_row=header_row + 1,
            start_column=1,
            end_row=header_row + 1,
            end_column=len(columns),
        )
        empty_cell = ws.cell(
            row=header_row + 1,
            column=1,
            value='No records matched the selected report filters.',
        )
        empty_cell.font = META_FONT
        empty_cell.fill = ZEBRA_FILL
        empty_cell.border = CELL_BORDER
        empty_cell.alignment = Alignment(horizontal='center', vertical='center')
        ws.row_dimensions[header_row + 1].height = 24
    else:
        for r_offset, row_tuple in enumerate(df.itertuples(index=False, name=None), start=1):
            row_idx = header_row + r_offset
            fill = ZEBRA_FILL if r_offset % 2 == 0 else WHITE_FILL
            for c_idx, raw_val in enumerate(row_tuple, start=1):
                clean_val = sanitize_excel_value(raw_val)
                cell = ws.cell(row=row_idx, column=c_idx, value=clean_val)
                cell.font = BODY_FONT
                cell.fill = fill
                cell.border = CELL_BORDER
                fmt = _infer_number_format(columns[c_idx - 1], clean_val)
                if fmt:
                    cell.number_format = fmt
                    cell.alignment = Alignment(horizontal='right', vertical='center')
                else:
                    cell.alignment = Alignment(horizontal='left', vertical='center')
            ws.row_dimensions[row_idx].height = 19

    # Freeze header & enable auto-filter
    ws.freeze_panes = f'A{header_row + 1}'
    last_row = max(ws.max_row, header_row)
    ws.auto_filter.ref = f'A{header_row}:{get_column_letter(len(columns))}{last_row}'
    _auto_fit_columns(ws, len(columns))
    return ws


def _write_kv_summary_sheet(
    wb: Workbook,
    sheet_name: str,
    title: str,
    metrics: list[tuple[str, Any]],
    filters: AnalyticsFilters,
    first_sheet: bool = True,
):
    df = pd.DataFrame(metrics, columns=['Metric', 'Value'])
    ws = _write_dataframe_sheet(wb, sheet_name, title, df, filters, first_sheet=first_sheet)
    for row_idx in range(5, ws.max_row + 1):
        ws.cell(row=row_idx, column=1).font = BOLD_FONT
    return ws


def workbook_to_bytes(wb: Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def build_platform_overview_workbook(filters: AnalyticsFilters) -> Workbook:
    wb = Workbook()
    ov = build_platform_overview(filters)
    metrics = [
        ('Total Registered Users', ov['total_users']),
        ('Active Users', ov['active_users']),
        ('Inactive Users', ov['inactive_users']),
        ('Students', ov['total_students']),
        ('Instructors', ov['total_instructors']),
        ('Administrators', ov['total_admins']),
        ('Total Courses', ov['total_courses']),
        ('Published Courses', ov['published_courses']),
        ('Draft Courses', ov['draft_courses']),
        ('Archived Courses', ov['archived_courses']),
        ('Total Enrollments', ov['total_enrollments']),
        ('Active Enrollments', ov['active_enrollments']),
        ('Completed Enrollments', ov['completed_enrollments']),
        ('Completion Rate (%)', ov['completion_rate']),
        ('Average Course Progress (%)', ov['avg_progress']),
        ('Median Course Progress (%)', ov['median_progress']),
        ('Total Quizzes', ov['total_quizzes']),
        ('Submitted Quiz Attempts', ov['quiz_attempts_count']),
        ('Average Quiz Score (%)', ov['avg_quiz_score']),
        ('Quiz Pass Rate (%)', ov['quiz_pass_rate']),
        ('Total Assignments', ov['total_assignments']),
        ('Total Submissions', ov['total_submissions']),
        ('Pending Grading Submissions', ov['pending_submissions']),
        ('Graded Submissions', ov['graded_submissions']),
    ]
    _write_kv_summary_sheet(
        wb, 'Executive Summary', 'Lumina LMS — Platform Overview Report', metrics, filters, first_sheet=True
    )
    _write_dataframe_sheet(
        wb, 'Course Snapshot', 'Course Performance Snapshot', build_course_analytics_df(filters), filters
    )
    _write_dataframe_sheet(
        wb, 'Enrollment Trends', 'Monthly Enrollment Trends', build_enrollment_trends_df(filters), filters
    )
    return wb


def build_student_performance_workbook(filters: AnalyticsFilters) -> Workbook:
    wb = Workbook()
    df = build_student_performance_df(filters)
    prog_stats = safe_numeric_stats(df['Avg Progress (%)']) if not df.empty else safe_numeric_stats([])
    quiz_stats = safe_numeric_stats(df['Avg Quiz Score (%)']) if not df.empty else safe_numeric_stats([])
    metrics = [
        ('Total Students in Report', int(len(df))),
        ('Mean Progress (%)', prog_stats['mean']),
        ('Median Progress (%)', prog_stats['median']),
        ('Min Progress (%)', prog_stats['min']),
        ('Max Progress (%)', prog_stats['max']),
        ('Mean Quiz Score (%)', quiz_stats['mean']),
        ('Median Quiz Score (%)', quiz_stats['median']),
        ('Total Quiz Attempts', int(df['Quiz Attempts'].sum()) if not df.empty else 0),
        ('Total Submissions', int(df['Assignment Submissions'].sum()) if not df.empty else 0),
    ]
    _write_kv_summary_sheet(
        wb, 'Summary', 'Lumina LMS — Student Performance Summary', metrics, filters, first_sheet=True
    )
    _write_dataframe_sheet(
        wb, 'Student Performance', 'Student Performance Details', df, filters
    )
    return wb


def build_course_performance_workbook(filters: AnalyticsFilters) -> Workbook:
    wb = Workbook()
    df = build_course_analytics_df(filters)
    prog_stats = safe_numeric_stats(df['Avg Progress (%)']) if not df.empty else safe_numeric_stats([])
    metrics = [
        ('Total Courses in Report', int(len(df))),
        ('Total Enrollments', int(df['Enrollments'].sum()) if not df.empty else 0),
        ('Total Completions', int(df['Completions'].sum()) if not df.empty else 0),
        ('Mean Course Progress (%)', prog_stats['mean']),
        ('Median Course Progress (%)', prog_stats['median']),
        ('Total Quiz Attempts', int(df['Quiz Attempts'].sum()) if not df.empty else 0),
        ('Total Submissions', int(df['Assignment Submissions'].sum()) if not df.empty else 0),
    ]
    _write_kv_summary_sheet(
        wb, 'Summary', 'Lumina LMS — Course Performance Summary', metrics, filters, first_sheet=True
    )
    _write_dataframe_sheet(
        wb, 'Course Performance', 'Course Performance Details', df, filters
    )
    return wb


def build_instructor_performance_workbook(filters: AnalyticsFilters) -> Workbook:
    wb = Workbook()
    df = build_instructor_analytics_df(filters)
    metrics = [
        ('Total Instructors in Report', int(len(df))),
        ('Total Courses Created', int(df['Total Courses'].sum()) if not df.empty else 0),
        ('Published Courses', int(df['Published Courses'].sum()) if not df.empty else 0),
        ('Draft Courses', int(df['Draft Courses'].sum()) if not df.empty else 0),
        ('Total Enrollments', int(df['Total Enrollments'].sum()) if not df.empty else 0),
        ('Total Quiz Attempts', int(df['Quiz Attempts'].sum()) if not df.empty else 0),
        ('Total Submissions', int(df['Assignment Submissions'].sum()) if not df.empty else 0),
    ]
    _write_kv_summary_sheet(
        wb, 'Summary', 'Lumina LMS — Instructor Performance Summary', metrics, filters, first_sheet=True
    )
    _write_dataframe_sheet(
        wb, 'Instructor Performance', 'Instructor Performance Details', df, filters
    )
    return wb


def build_assessment_workbook(filters: AnalyticsFilters) -> Workbook:
    wb = Workbook()
    data = build_assessment_analytics(filters)
    q_df = data['quizzes_df']
    att_df = data['quiz_attempts_df']
    a_df = data['assignments_df']
    sub_df = data['submissions_df']
    score_stats = safe_numeric_stats(att_df['Percentage (%)']) if not att_df.empty else safe_numeric_stats([])

    metrics = [
        ('Total Quizzes', int(len(q_df))),
        ('Submitted Quiz Attempts', int(len(att_df))),
        ('Mean Quiz Score (%)', score_stats['mean']),
        ('Median Quiz Score (%)', score_stats['median']),
        ('Total Assignments', int(len(a_df))),
        ('Total Submissions', int(len(sub_df))),
        ('Pending Submissions', int(a_df['Pending'].sum()) if not a_df.empty else 0),
        ('Graded Submissions', int(a_df['Graded'].sum()) if not a_df.empty else 0),
    ]
    _write_kv_summary_sheet(
        wb, 'Summary', 'Lumina LMS — Assessment Report Summary', metrics, filters, first_sheet=True
    )
    _write_dataframe_sheet(wb, 'Quiz Summary', 'Quiz Performance Summary', q_df, filters)
    _write_dataframe_sheet(wb, 'Quiz Attempts', 'Individual Quiz Attempts', att_df, filters)
    _write_dataframe_sheet(wb, 'Assignment Summary', 'Assignment Summary', a_df, filters)
    _write_dataframe_sheet(wb, 'Assignment Submissions', 'Individual Assignment Submissions', sub_df, filters)
    return wb


REPORT_REGISTRY = {
    'platform_overview': {
        'title': 'Platform Overview Report',
        'description': 'Executive summary of users, courses, enrollments, completion rates, and monthly trends.',
        'sheets': 'Executive Summary, Course Snapshot, Enrollment Trends',
        'icon': 'dashboard',
        'builder': build_platform_overview_workbook,
    },
    'student_performance': {
        'title': 'Student Performance Report',
        'description': 'Per-student enrollments, lesson completions, quiz scores, pass rates, and assignment progress.',
        'sheets': 'Summary, Student Performance',
        'icon': 'school',
        'builder': build_student_performance_workbook,
    },
    'course_performance': {
        'title': 'Course Performance Report',
        'description': 'Enrollment counts, completion rates, mean/median progress, and assessment activity by course.',
        'sheets': 'Summary, Course Performance',
        'icon': 'menu_book',
        'builder': build_course_performance_workbook,
    },
    'instructor_performance': {
        'title': 'Instructor Performance Report',
        'description': 'Course counts, publish breakdown, unique students, enrollments, and assessment volume per instructor.',
        'sheets': 'Summary, Instructor Performance',
        'icon': 'co_present',
        'builder': build_instructor_performance_workbook,
    },
    'assessment_report': {
        'title': 'Assessment Report',
        'description': 'Comprehensive workbook covering quizzes, individual attempts, assignments, and grading status.',
        'sheets': 'Summary, Quiz Summary, Quiz Attempts, Assignment Summary, Assignment Submissions',
        'icon': 'quiz',
        'builder': build_assessment_workbook,
    },
}
