from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from courses.models import Category, Course
from enrollments.models import Enrollment

from .forms import ContactForm
from .permissions import admin_required, instructor_required, student_required

STITCH_COURSE_IMAGES = (
    'images/stitch/lumina_02_dc88c4577b38.png',
    'images/stitch/lumina_03_3838eadac950.png',
    'images/stitch/lumina_04_634744f48850.png',
    'images/stitch/lumina_05_4d1488276d57.png',
    'images/stitch/lumina_06_e54e3274fbca.png',
    'images/stitch/lumina_15_a7f52e6da660.png',
)


def home(request):
    """Public landing page backed by real published courses and live counts."""
    popular_courses = list(
        Course.objects.filter(status=Course.Status.PUBLISHED)
        .select_related('category', 'instructor')
        .order_by('-created_at')[:3]
    )
    for idx, course in enumerate(popular_courses):
        course.fallback_image = STITCH_COURSE_IMAGES[idx % len(STITCH_COURSE_IMAGES)]

    context = {
        'popular_courses': popular_courses,
        'published_course_count': Course.objects.filter(
            status=Course.Status.PUBLISHED
        ).count(),
        'active_category_count': Category.objects.filter(is_active=True).count(),
        'total_enrollment_count': Enrollment.objects.count(),
    }
    return render(request, 'public/home.html', context)


def about(request):
    """Public About Us page."""
    return render(request, 'public/about.html')


def contact(request):
    """
    Public Contact Us page with CSRF-protected ContactForm validation.
    Per approved Decision 2, does not persist inquiries to a database table.
    """
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            messages.success(
                request,
                f"Thank you, {form.cleaned_data['full_name']}! "
                "Your message has been received and our team will respond shortly.",
            )
            return redirect('core:contact')
    else:
        form = ContactForm()

    return render(request, 'public/contact.html', {'form': form})


def custom_403(request, exception=None):
    return render(request, '403.html', status=403)


def custom_404(request, exception=None):
    return render(request, '404.html', status=404)


@login_required
def dashboard_redirect(request):
    """Redirect authenticated users to their role-appropriate dashboard."""
    if request.user.role == 'ADMIN':
        return redirect('core:admin_dashboard')
    if request.user.role == 'INSTRUCTOR':
        return redirect('core:instructor_dashboard')
    return redirect('core:student_dashboard')


@student_required
def student_dashboard(request):
    """Delegate to the full animated Stage 4 Student Dashboard."""
    from enrollments.views import student_dashboard as enrollments_student_dashboard

    return enrollments_student_dashboard(request)


@instructor_required
def instructor_dashboard(request):
    """Delegate to the full animated Stage 6 Instructor Dashboard."""
    from courses.instructor_views import dashboard as courses_instructor_dashboard

    return courses_instructor_dashboard(request)


@admin_required
def admin_dashboard(request):
    """Delegate to the full animated Stage 7 Custom Admin Portal Dashboard."""
    from .admin_views import dashboard as core_admin_dashboard

    return core_admin_dashboard(request)
