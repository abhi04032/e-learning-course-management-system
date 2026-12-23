from django.core.paginator import Paginator
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, render

from core.views import STITCH_COURSE_IMAGES
from enrollments.models import Enrollment

from .models import Category, Course, Lesson, Module


def catalog(request):
    """Public Course Catalog with real search, category, level filter, and pagination."""
    courses_qs = (
        Course.objects.filter(status=Course.Status.PUBLISHED)
        .select_related('category', 'instructor')
        .order_by('course_code')
    )

    search_query = request.GET.get('q', '').strip()
    active_category = request.GET.get('category', '').strip()
    active_level = request.GET.get('level', '').strip().upper()

    if search_query:
        courses_qs = courses_qs.filter(
            Q(title__icontains=search_query)
            | Q(course_code__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(instructor__username__icontains=search_query)
            | Q(instructor__first_name__icontains=search_query)
            | Q(instructor__last_name__icontains=search_query)
        )

    if active_category:
        courses_qs = courses_qs.filter(category__slug=active_category)

    valid_levels = {choice[0] for choice in Course.Level.choices}
    if active_level in valid_levels:
        courses_qs = courses_qs.filter(level=active_level)
    else:
        active_level = ''

    paginator = Paginator(courses_qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    for idx, course in enumerate(page_obj.object_list):
        course.fallback_image = STITCH_COURSE_IMAGES[idx % len(STITCH_COURSE_IMAGES)]

    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.filter(is_active=True).order_by('name'),
        'levels': Course.Level.choices,
        'search_query': search_query,
        'active_category': active_category,
        'active_level': active_level,
        'query_string': query_params.urlencode(),
        'total_results': paginator.count,
    }
    return render(request, 'public/course_catalog.html', context)


def detail(request, slug: str):
    """Public Course Details showing real curriculum, stats, and instructor profile."""
    published_lessons = Lesson.objects.filter(is_published=True).order_by('order_index')
    published_modules = (
        Module.objects.filter(is_published=True)
        .prefetch_related(Prefetch('lessons', queryset=published_lessons))
        .order_by('order_index')
    )

    course = get_object_or_404(
        Course.objects.filter(status=Course.Status.PUBLISHED)
        .select_related('category', 'instructor', 'instructor__profile')
        .prefetch_related(Prefetch('modules', queryset=published_modules)),
        slug=slug,
    )

    lesson_count = sum(len(mod.lessons.all()) for mod in course.modules.all())
    enrollment_count = Enrollment.objects.filter(course=course).count()

    user_enrollment = None
    if request.user.is_authenticated and request.user.role == 'STUDENT':
        user_enrollment = Enrollment.objects.filter(
            student=request.user,
            course=course,
        ).first()

    # Deterministic fallback thumbnail based on course PK
    fallback_image = STITCH_COURSE_IMAGES[course.pk % len(STITCH_COURSE_IMAGES)]

    context = {
        'course': course,
        'lesson_count': lesson_count,
        'enrollment_count': enrollment_count,
        'user_enrollment': user_enrollment,
        'fallback_image': fallback_image,
    }
    return render(request, 'public/course_detail.html', context)
