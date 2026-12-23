# Lumina LMS — E-Learning Course and Learning Management System

> **Project Status:** **Complete (Stages 1–10 — Final Documentation & Submission Package Ready)**  
> **Verification:** `python manage.py check` — `0` issues | Full Django Test Suite — **`99/99` passed** (isolated in-memory SQLite)

---

## Overview

**Lumina LMS** is a full-stack, role-based **E-Learning Course and Learning Management System (LMS)** built as an internship project. It centralizes course authoring, enrollment, structured curriculum delivery, progress tracking, server-timed MCQ quizzes, assignment grading, custom platform administration, **Pandas / NumPy** analytics, and styled **OpenPyXL** Excel reporting inside a responsive, animated Django web application.

---

## Key Features Implemented

### Public Website
- Responsive **Home**, **About Us**, and **Contact Us** (CSRF-protected `ContactForm`, no DB persistence).
- Live **Course Catalog** (`/courses/`) with search, category pills, level filtering, and pagination.
- **Course Details** (`/courses/<slug>/`) displaying ordered modules/lessons and instructor bio (draft courses return `404`).

### Authentication & Role-Based Access Control (`accounts`)
- Custom `accounts.User` model (`db_table = 'users'`) with unique `email` and `role` (`ADMIN`, `INSTRUCTOR`, `STUDENT`).
- Email/username login, remember-me, open-redirect protection, student-only public registration, POST-only logout, profile editing, and password change preserving the active session.

### Student Portal (`enrollments`, `assessments`)
- **Student Dashboard** with live KPI counters and **Continue Learning**.
- **My Courses**, enrollment (duplicate-blocked), and ordered **Lesson Player** backed by centralized `Decimal` progress tracking (`enrollments/services.py`).
- Interactive single-choice MCQ **Quiz Runner** with **authoritative server-side timer enforcement**, pre-submission `is_correct` secrecy, automatic grading, and answer review.
- **Assignments** with `is_late` tracking, text/link submission, grading status, marks, and written feedback.

### Instructor Studio (`courses.instructor_*`, `assessments.instructor_*`)
- Stitch-aligned **Dashboard** with live metrics, animated bar chart, activity feed, and pending grading queue.
- **Course CRUD** (ownership assigned strictly server-side from `request.user`), Draft/Publish toggle, **Module & Lesson CRUD** with unique-constraint-safe reordering.
- Single-choice **MCQ Builder** (2–4 options, strictly 1 correct) and **Assignment Grading Queue** (`grade_submission()`).
- Privacy-scoped **Student Roster & Progress Detail** with strict cross-instructor isolation (`HTTP 403`).

### Custom Admin Console (`core.admin_*`)
- Dedicated **`/admin-portal/`** dashboard (Django's **`/admin/`** retained intact as fallback).
- **User Management** with self-deactivation, self-demotion, last-active-admin, and superuser protections.
- **Category CRUD** with `ProtectedError`-safe deletion.
- Platform-wide **Course, Enrollment, Quiz, Assignment & Submission Oversight**.

### Analytics & Excel Reporting (`analytics`, `reports_excel`)
- **Analytics Dashboard** (`/admin-portal/analytics/`) powered by **Pandas `3.1.2`** (monthly period trends, `groupby().agg()`, merges) and **NumPy `2.4.6`** (`np.isfinite` safe stats, vectorized `np.where`).
- **Excel Report Center** (`/admin-portal/reports/`) streaming **5 styled, multi-sheet, formula-injection-safe `.xlsx` workbooks** in memory (`io.BytesIO`):
  1. Platform Overview Report
  2. Student Performance Report
  3. Course Performance Report
  4. Instructor Performance Report
  5. Assessment Report

---

## Verified Technology Stack

| Layer / Purpose | Technology | Verified Version |
| :--- | :--- | :--- |
| **Language** | Python | `3.11.9` |
| **Web Framework** | Django | `5.2.20` |
| **Database** | MySQL Server (`mysqlclient`) | `26.10` (`2.3.2`) |
| **Environment Config** | `python-dotenv` | `1.2.4` |
| **Data Processing** | Pandas | `3.1.2` |
| **Numerical Computing** | NumPy | `2.4.6` |
| **Excel Reporting** | OpenPyXL | `3.1.5` |
| **Frontend** | HTML5, CSS3, JavaScript, Tailwind Play CDN, Google Fonts, Material Symbols | Lumina Design System |
| **Version Control** | Git & GitHub | Local repository |

---

## Quick Start (Windows PowerShell)

For full first-time setup instructions, see [INSTALLATION_GUIDE.md](documentation/INSTALLATION_GUIDE.md).

```powershell
# 1. Create & activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install packages
.\venv\Scripts\python.exe -m pip install Django==5.2.20 mysqlclient==2.3.2 python-dotenv==1.2.4 pandas==3.1.2 numpy==2.4.6 openpyxl==3.1.5

# 3. Copy .env.example to .env and fill in your local MySQL credentials
Copy-Item .env.example .env

# 4. Run migrations & create an admin superuser
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser

# 5. Verify & launch
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py runserver
```

### Main URLs
- **Public Site:** `http://127.0.0.1:8000/`, `/about/`, `/contact/`, `/courses/`
- **Authentication:** `/accounts/login/`, `/accounts/register/`, `/accounts/profile/`
- **Student Portal:** `/student/dashboard/`, `/student/courses/`, `/student/quizzes/`, `/student/assignments/`
- **Instructor Studio:** `/instructor/dashboard/`, `/instructor/courses/`, `/instructor/students/`, `/instructor/quizzes/`, `/instructor/assignments/`, `/instructor/submissions/`
- **Admin Console:** `/admin-portal/` *(Django Admin fallback: `/admin/`)*
- **Analytics & Excel Reports:** `/admin-portal/analytics/`, `/admin-portal/reports/`

---

## Repository Structure

```text
E-Learning-LMS/
├── config/                         # Django settings, root URLs, WSGI/ASGI
├── core/                           # TimeStampedModel, RBAC, public pages, Admin Portal, integration tests
├── accounts/                       # Custom User (users), UserProfile, auth & profile views
├── courses/                        # Categories, Courses, Modules, Lessons + Instructor Studio
├── enrollments/                    # Enrollments, LessonProgress, progress service, Student Portal
├── assessments/                    # Quizzes, MCQs, Attempts, Assignments, Submissions, server-side timer
├── analytics/                      # Zero-model Pandas & NumPy analytics engine & dashboard
├── reports_excel/                  # Zero-model OpenPyXL .xlsx workbook builders & Report Center
├── templates/                      # Shared layouts, partials & role templates
├── static/                         # lumina.css, lumina.js & 15 deduplicated Stitch PNGs
├── documentation/                  # Complete project & internship submission documentation
├── design_reference/               # Local-only raw Google Stitch reference assets (excluded from Git)
├── .env.example                    # Environment variable template (no real credentials)
├── .gitignore                      # Excludes venv/, .env, backups/, media/, caches
└── manage.py                       # Django CLI entry point
```

---

## Running Tests (Isolated In-Memory SQLite)

```powershell
@'
import os, sys, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import config.settings as cfg
cfg.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
django.setup()
from django.test.runner import DiscoverRunner
failures = DiscoverRunner(verbosity=2, interactive=False).run_tests([
    'core.test_integration', 'analytics.tests', 'reports_excel.tests',
    'core.tests', 'courses.tests', 'assessments.tests',
    'enrollments.tests', 'accounts.tests',
])
sys.exit(failures)
'@ | .\venv\Scripts\python.exe -
```

---

## Complete Documentation

- [Final Internship Project Report](documentation/FINAL_PROJECT_REPORT.md)
- [Technical Documentation](documentation/TECHNICAL_DOCUMENTATION.md)
- [Installation & Setup Guide](documentation/INSTALLATION_GUIDE.md)
- [User Manual (Student, Instructor & Admin)](documentation/USER_MANUAL.md)
- [Testing & Quality Assurance Report](documentation/TESTING_REPORT.md)
- [Viva & Interview Questions & Answers (45 Q&As)](documentation/VIVA_QUESTIONS_AND_ANSWERS.md)
- [Presentation Outline (15 Slides)](documentation/PRESENTATION_OUTLINE.md)
- [Frontend Implementation Log](documentation/FRONTEND_IMPLEMENTATION.md)
- [Database Design Specification](documentation/DATABASE_DESIGN.md)

*(Internal planning documents and raw design reference exports are kept locally and excluded from the public GitHub repository.)*

---

## Deferred Features & Notes

Binary file uploads (`MEDIA_ROOT`/Pillow), SMTP password reset emails, immutable audit-log table, in-app notifications, certificates, scheduled/stored Excel exports, role-scoped self-service Excel exports, and automated Playwright browser screenshots are intentionally deferred beyond the approved MVP scope.
