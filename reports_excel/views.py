from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render

from accounts.models import User
from analytics.services import parse_analytics_filters
from core.permissions import admin_required
from courses.models import Course

from .builders import REPORT_REGISTRY, safe_filename, workbook_to_bytes

XLSX_CONTENT_TYPE = (
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
)


@admin_required
def report_center(request):
    """Admin-only Excel Report Center for downloading formatted OpenPyXL workbooks."""
    filters = parse_analytics_filters(request.GET)
    query_string = '&'.join(
        f'{k}={v}' for k, v in filters.as_query_dict().items()
    )
    reports = [
        {
            'key': key,
            'title': meta['title'],
            'description': meta['description'],
            'sheets': meta['sheets'],
            'icon': meta['icon'],
        }
        for key, meta in REPORT_REGISTRY.items()
    ]
    return render(
        request,
        'admin_portal/report_center.html',
        {
            'reports': reports,
            'filters': filters,
            'query_string': query_string,
            'courses': Course.objects.order_by('course_code'),
            'instructors': User.objects.filter(role=User.Role.INSTRUCTOR).order_by(
                'first_name', 'username'
            ),
            'students': User.objects.filter(role=User.Role.STUDENT).order_by(
                'first_name', 'username'
            ),
        },
    )


@admin_required
def download_report(request, report_type: str):
    """Generate and stream a formatted `.xlsx` workbook in memory (never saved to disk)."""
    meta = REPORT_REGISTRY.get(report_type)
    if meta is None:
        raise Http404('Requested Excel report does not exist.')

    filters = parse_analytics_filters(request.GET)
    if not filters.is_valid:
        messages.error(request, ' '.join(filters.errors))
        return redirect('reports_excel:report_center')

    wb = meta['builder'](filters)
    payload = workbook_to_bytes(wb)
    filename = safe_filename(report_type)

    response = HttpResponse(payload, content_type=XLSX_CONTENT_TYPE)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'no-store'
    return response
