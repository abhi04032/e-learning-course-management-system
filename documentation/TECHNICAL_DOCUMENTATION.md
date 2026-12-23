# Lumina LMS — Technical Documentation

| Attribute | Details |
| :--- | :--- |
| **System Name** | Lumina LMS — E-Learning Course and Learning Management System |
| **Framework** | Django `5.2.20` on Python `3.11.9` |
| **Database** | MySQL `26.10` (`elearning_lms`, `mysqlclient 2.3.2`) |
| **Analytics & Excel** | Pandas `3.1.2`, NumPy `2.4.6`, OpenPyXL `3.1.5` |
| **Documentation Version** | 1.0 (Final — Stages 1–10) |

---

## 1. Repository & Directory Structure

```text
E-Learning-LMS/
├── config/                         # Project configuration (settings.py, urls.py, wsgi.py, asgi.py)
├── core/                           # Shared base model, RBAC permissions, public views, Admin Portal
│   ├── models.py                   # Abstract TimeStampedModel
│   ├── permissions.py              # role_required, admin_required, instructor_required, student_required + Mixins
│   ├── forms.py                    # ContactForm (no DB table)
│   ├── views.py                    # Home, About, Contact, 403/404, dashboard delegates
│   ├── admin_forms.py              # AdminUserUpdateForm, AdminCategoryForm
│   ├── admin_views.py              # Custom Admin Portal dashboard, CRUD, oversight
│   ├── admin_urls.py               # `admin_portal:` namespace mounted at /admin-portal/
│   ├── tests.py                    # Public + Admin Portal tests (15 tests)
│   └── test_integration.py         # Full E2E lifecycle, 4-role matrix, query-efficiency tests (4 tests)
├── accounts/                       # Custom User (users) & UserProfile (user_profiles), auth/profile views
├── courses/                        # Category, Course, Module, Lesson + Public catalog + Instructor Studio
│   ├── instructor_forms.py         # Course, Module, Lesson forms (instructor excluded!)
│   ├── instructor_views.py         # Instructor dashboard, CRUD, safe reordering, student roster
│   └── instructor_urls.py          # `instructor:` namespace mounted at /instructor/
├── enrollments/                    # Enrollment, LessonProgress, centralized progress service, Student Portal
│   └── services.py                 # recalculate_progress(), set_lesson_completion()
├── assessments/                    # Quizzes, MCQs, Attempts, Responses, Assignments, Submissions
│   ├── services.py                 # Server-side deadlines, auto-grading, assignment grading, RBAC guard
│   ├── instructor_forms.py         # Quiz, MCQ, Assignment, Grading forms
│   └── instructor_views.py         # Quiz/MCQ builder, assignment CRUD, grading queue
├── analytics/                      # Zero-model Pandas + NumPy analytics engine & dashboard
│   └── services.py                 # Filter validation, DataFrames, NumPy stats
├── reports_excel/                  # Zero-model OpenPyXL styled multi-sheet Excel exporter
│   └── builders.py                 # Formula-injection-safe in-memory .xlsx builders
├── templates/                      # Reusable base layouts, partials, public, auth, student, instructor, admin
├── static/                         # css/lumina.css, js/lumina.js, images/stitch/ (15 deduplicated PNGs)
├── documentation/                  # PRD, DB design, decisions, setup, frontend log, final Stage 10 docs
├── design_reference/               # Local-only raw Google Stitch reference assets (excluded from Git)
├── backups/                        # Gitignored MySQL backup (elearning_lms_pre_custom_user.sql)
├── .env.example                    # Safe environment variable template (no real secrets)
├── .gitignore                      # Excludes venv/, .env, backups/, media/, caches, DB dumps
├── manage.py                       # Django CLI entry point
└── README.md                       # Repository overview & quickstart
```

---

## 2. Django Applications Overview

| App | Models (Tables) | Primary Responsibility |
| :--- | :--- | :--- |
| `core` | Abstract `TimeStampedModel` (0 tables) | Public site, error handlers, RBAC helpers, Custom Admin Portal (`/admin-portal/`), E2E integration tests |
| `accounts` | `User` (`users`), `UserProfile` (`user_profiles`) | Authentication, student-only public registration, role redirects, profile & password change |
| `courses` | `Category`, `Course`, `Module`, `Lesson` | Public catalog/details and Instructor Studio course/module/lesson CRUD & student roster |
| `enrollments` | `Enrollment`, `LessonProgress` | Course enrollment, Student Dashboard, My Courses, Lesson Player, centralized progress calculation |
| `assessments` | `Quiz`, `Question`, `QuestionOption`, `QuizAttempt`, `QuizResponse`, `Assignment`, `Submission` | Timed single-choice MCQ quizzes, auto-grading, assignment submission/grading, instructor builder |
| `analytics` | None | ORM → Pandas DataFrames → NumPy statistical summaries & Admin Analytics Dashboard |
| `reports_excel` | None | OpenPyXL multi-sheet `.xlsx` generation streamed in memory via `io.BytesIO` |

---

## 3. Key Business Logic & Services

### A. Progress Tracking (`enrollments/services.py`)
- **`recalculate_progress(enrollment)`:** Computes `completed_lessons / total_published_lessons * 100` using `Decimal` + `ROUND_HALF_UP`, safely returning `0.00` for zero-lesson courses, auto-marking `Enrollment.Status.COMPLETED` at `100.00%` (while preserving `DROPPED` status).
- **`set_lesson_completion(enrollment, lesson, is_completed)`:** Validates the lesson belongs to the enrolled course, updates `LessonProgress` and `completed_at`, and atomically triggers `recalculate_progress()`.

### B. Quiz Deadlines, Answer Secrecy & Grading (`assessments/services.py`)
- **`check_can_manage_course_assessments(user, course)`:** Allows only `ADMIN` or `course.instructor_id == user.pk`.
- **`get_student_safe_quiz_questions(quiz)`:** Strips `is_correct` flags before rendering active quiz attempts.
- **`get_attempt_deadline(attempt)`:** Authoritative deadline = `min(started_at + time_limit_minutes, quiz.available_until)` using persisted DB fields only.
- **`is_attempt_expired(attempt, at_time)`:** `True` strictly when `now > deadline` (inclusive boundary: `now == deadline` accepted).
- **`finalize_expired_attempt(attempt, at_time)`:** Row-locked (`select_for_update()`), idempotent finalization grading **only** responses persisted on the server before expiration.
- **`record_quiz_response(...)` & `submit_quiz_attempt(...)`:** Lock the attempt row, enforce ownership & deadline, validate option belongs to question, ignore client scores/timestamps, and store immutable historical score snapshots.
- **`submit_assignment(...)` & `grade_submission(...)`:** Compute `is_late` snapshot from `due_date`, prevent duplicate submissions and self-grading, and validate `0 <= marks <= max_marks`.

### C. Safe Sibling Reordering (`courses/instructor_views.py`)
- `module_move` and `lesson_move` swap `order_index` inside `transaction.atomic()` via a temporary high value (`max_idx + 100`) so MySQL/SQLite unique constraints (`uq_modules_course_order`, `uq_lessons_module_order`) never raise `IntegrityError`.

### D. Analytics & Excel (`analytics/services.py`, `reports_excel/builders.py`)
- `parse_analytics_filters()` validates query parameters without 500s.
- `safe_numeric_stats()` uses NumPy finite-value filtering (`np.isfinite`) for safe `mean`/`median`/`min`/`max`/`std`.
- `sanitize_excel_value()` neutralizes formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`, including after leading whitespace) while preserving genuine Excel numbers.

---

## 4. URL Routing Structure (`config/urls.py`)

| Prefix | Included Module / Namespace | Access Level |
| :--- | :--- | :--- |
| `/admin/` | Django built-in Admin | Staff / Superuser |
| `/` | `core.urls` (`core:`) | Public + role-redirect entrypoints |
| `/accounts/` | `accounts.urls` (`accounts:`) | Public auth + authenticated profile |
| `/courses/` | `courses.urls` (`courses:`) | Public catalog & published details |
| `/instructor/` | `courses.instructor_urls` (`instructor:`) | `INSTRUCTOR` (own) / `ADMIN` |
| `/admin-portal/analytics/` | `analytics.urls` (`analytics:`) | `ADMIN` only |
| `/admin-portal/reports/` | `reports_excel.urls` (`reports_excel:`) | `ADMIN` only |
| `/admin-portal/` | `core.admin_urls` (`admin_portal:`) | `ADMIN` only |
| `/` (student paths) | `enrollments.urls` (`enrollments:`) & `assessments.urls` (`assessments:`) | `STUDENT` (enrolled / own) |

Custom error handlers: `handler403 = 'core.views.custom_403'`, `handler404 = 'core.views.custom_404'`.

---

## 5. Configuration & Database Connection (No Secrets)

`config/settings.py` calls `load_dotenv(BASE_DIR / '.env')` and reads MySQL connection settings exclusively from environment variables:

- `DB_ENGINE` (default: `django.db.backends.mysql`)
- `DB_NAME` (default: `elearning_lms`)
- `DB_USER` (default: `lms_user`)
- `DB_PASSWORD` (read from local `.env`, never hardcoded or committed)
- `DB_HOST` (default: `localhost`)
- `DB_PORT` (default: `3306`)
- `OPTIONS`: `charset='utf8mb4'`, `init_command="SET sql_mode='STRICT_TRANS_TABLES'"`
- `AUTH_USER_MODEL = 'accounts.User'`
- `TEMPLATES[0]['DIRS'] = [BASE_DIR / 'templates']`
- `STATICFILES_DIRS = [BASE_DIR / 'static']`

---

## 6. Security Controls Summary

- **Authentication & Sessions:** Django password hashing (`PBKDF2`), `update_session_auth_hash()` on password change, `url_has_allowed_host_and_scheme()` open-redirect protection, POST-only logout.
- **RBAC & Object Ownership:** Server-side decorators (`@student_required`, `@instructor_required`, `@admin_required`) plus `check_can_manage_course_assessments()` and `ensure_enrolled_student()`.
- **Admin Privilege Guards:** `AdminUserUpdateForm` excludes `password`, `is_superuser`, `groups`, `user_permissions`; blocks self-deactivation, self-demotion, last-active-admin removal, and non-superuser edits of superusers.
- **CSRF & State Safety:** `CsrfViewMiddleware` enabled globally; all destructive/state-changing routes require `@require_POST`.
- **SQL / XSS / Excel Safety:** Zero raw SQL (`raw`/`extra`/`cursor.execute`), zero `mark_safe`/`|safe`/`autoescape off`, and CWE-1236 formula-injection sanitization in OpenPyXL exports.
- **No Disk Persistence of Exports:** `.xlsx` workbooks stream from `io.BytesIO` with `X-Content-Type-Options: nosniff` and `Cache-Control: no-store`.

---

## 7. Frontend Design System

- **CSS:** `static/css/lumina.css` — palette variables (`#14213D`, `#3B82F6`, `#14B8A6`, `#F8FAFC`, `#FFFFFF`, `#0F172A`, `#64748B`, `#E2E8F0`), cards, buttons, badges, progress bars, tables, modals, toasts, quiz runner, bar charts, and `@media (prefers-reduced-motion: reduce)`.
- **JS:** `static/js/lumina.js` — mobile nav, sidebar drawer, scroll reveal, KPI counters (`[data-counter]`), progress bars (`[data-progress-width]`), vertical bar charts (`[data-bar-height]`), password toggles & strength meter, submit loading states, dropdowns, modals, toasts, and interactive quiz runner.
- **Media:** 15 deduplicated Stitch PNG assets under `static/images/stitch/`.
