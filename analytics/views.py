from django.shortcuts import render

from core.permissions import admin_required

from .services import AnalyticsFilters, build_analytics_context, parse_analytics_filters


@admin_required
def dashboard(request):
    """Admin-only Lumina Analytics Dashboard powered by ORM + Pandas + NumPy."""
    filters = parse_analytics_filters(request.GET)
    effective_filters = filters if filters.is_valid else AnalyticsFilters(errors=filters.errors)
    context = build_analytics_context(effective_filters)
    return render(request, 'admin_portal/analytics_dashboard.html', context)
