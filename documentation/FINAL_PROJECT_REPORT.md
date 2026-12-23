# Lumina LMS – E-Learning Course and Learning Management System

## Internship Project Report

**Submitted in partial fulfillment of the requirements for the degree of**  
**Bachelor of Technology (B.Tech.) in Information Technology**

**Submitted by:**  
**Patel Abhi Jayeshbhai**

**Department of Information Technology**  
**Sankalchand Patel University**  
**Visnagar, Gujarat, India**

| Submission Attribute | Details |
| :--- | :--- |
| **Project Title** | Lumina LMS – E-Learning Course and Learning Management System |
| **Document Type** | Internship Project Report |
| **Submitted By** | Patel Abhi Jayeshbhai |
| **Degree & Department** | Bachelor of Technology (B.Tech.), Information Technology |
| **University** | Sankalchand Patel University, Visnagar, Gujarat, India |
| **Internship Organization** | CS Vision |
| **Internship Guide / Mentor** | Prof. Mr. Chandan Kumar |
| **Internship Duration** | Six months (15 December 2026 – 15 June 2027) — *Ongoing* |
| **Submission Date** | `[Submission Date]` |
| **Repository / Version** | `E-Learning-LMS` |

---

## Table of Contents

- [1. Project Introduction](#1-project-introduction)
- [2. Problem Statement](#2-problem-statement)
- [3. Project Objectives](#3-project-objectives)
- [4. Existing System and Proposed System](#4-existing-system-and-proposed-system)
- [5. Technology Stack](#5-technology-stack)
- [6. System Architecture](#6-system-architecture)
- [7. Database Design](#7-database-design)
- [8. Module Descriptions](#8-module-descriptions)
- [9. System Workflows](#9-system-workflows)
- [10. User Roles and Permissions](#10-user-roles-and-permissions)
- [11. Analytics and Excel Reporting](#11-analytics-and-excel-reporting)
- [12. Testing and Quality Assurance](#12-testing-and-quality-assurance)
- [13. Results and Conclusion](#13-results-and-conclusion)
- [14. Limitations and Future Enhancements](#14-limitations-and-future-enhancements)
- [15. References](#15-references)

---

## 1. Project Introduction

E-learning platforms provide structured digital environments where educational institutions, organizations, and instructors deliver courses, track learner engagement, evaluate comprehension, and report outcomes. By centralizing curriculum content, enrollment, assessments, and progress tracking inside a web application, Learning Management Systems (LMS) eliminate fragmented workflows across email threads, standalone spreadsheets, and disconnected file folders.

**Lumina LMS** is a full-stack, role-based E-Learning Course and Learning Management System built during this internship using **Python**, **Django**, **MySQL**, **Pandas**, **NumPy**, and **OpenPyXL**, with a responsive, animated SaaS frontend adapted from local Google Stitch design reference assets (`design_reference/`, excluded from the GitHub repository; production runtime assets reside in `static/images/stitch/`).

### Project Scope
The completed implementation delivers:
- A **public website** (Home, About, Contact, Course Catalog, Course Details).
- **Role-based authentication** using a custom `accounts.User` model (`ADMIN`, `INSTRUCTOR`, `STUDENT`).
- Dedicated **Student**, **Instructor**, and **Admin** portals with strict server-side authorization.
- **Course curriculum management** (`Category → Course → Module → Lesson`) with unique ordering constraints.
- **Enrollment and centralized lesson progress calculation** using atomic transactions and `Decimal` arithmetic.
- **Single-choice MCQ Quizzes** with **server-side timer enforcement**, automatic grading, and answer secrecy before submission.
- **Assignments and grading workflows** with late-submission detection, written feedback, and instructor ownership checks.
- **Pandas & NumPy Analytics Dashboard** with live database aggregations and validated filters.
- **OpenPyXL Excel Report Center** streaming 5 styled, multi-sheet, formula-injection-safe `.xlsx` workbooks directly in memory.

Commercial payment processing, binary media uploads, SMTP password reset, certificates, notifications, and immutable audit logs are intentionally **deferred** outside the approved 15-table MVP scope.

---

## 2. Problem Statement

Without a centralized LMS, managing online courses across multiple learners and instructors creates recurring operational issues:

1. **Course Management Fragmentation:** Course outlines, lessons, and publishing states become scattered across documents and folders without consistent ordering or visibility control.
2. **Manual Enrollment Tracking:** Recording which student is enrolled in which course without database uniqueness constraints causes duplicates and unauthorized access.
3. **Unreliable Progress Tracking:** Calculating lesson completion percentages manually leads to inconsistent or stale progress figures.
4. **Assessment Integrity & Grading Bottlenecks:** Client-only timers or unvalidated quizzes allow cheating, premature answer exposure, or excessive attempts; manual score aggregation slows feedback.
5. **Cross-Instructor Isolation Risks:** Without strict ownership checks, instructors could accidentally view or modify another instructor's courses, student rosters, or submissions.
6. **Limited Administrative Oversight:** Platform administrators lack a unified view of users, categories, enrollments, draft/published courses, and assessment status.
7. **Slow Reporting & Spreadsheet Risk:** Building enrollment, performance, and grading reports manually in Excel is error-prone and vulnerable to formula injection when exporting untrusted user text.

---

## 3. Project Objectives

1. **Centralized Role-Based Platform:** Implement a unified Django LMS supporting `STUDENT`, `INSTRUCTOR`, and `ADMIN` roles with strict server-side RBAC.
2. **Normalized Relational Schema:** Design and migrate a 3NF MySQL database containing 15 core LMS tables plus 9 Django system tables (24 total) with foreign keys, unique constraints, check constraints, and composite indexes.
3. **Reliable Learning Progress:** Track lesson completions and maintain `enrollments.progress_percent` through a single transactional service (`enrollments/services.py`).
4. **Secure Assessments & Server-Side Timers:** Build single-choice MCQ quizzes with automatic grading, pre-submission answer secrecy, and authoritative server-calculated deadlines (`assessments/services.py`).
5. **Complete Instructor & Admin Portals:** Provide course/module/lesson CRUD, safe sibling reordering, submission grading, user/category governance, and safe deletion safeguards.
6. **Data Analytics & Excel Exports:** Leverage **Pandas** and **NumPy** for real-time statistical summaries and trend aggregation, and **OpenPyXL** for 5 formatted, formula-safe `.xlsx` report exports.
7. **Comprehensive Verification:** Validate security, end-to-end cross-app lifecycles, query efficiency, and Excel validity through automated Django tests (`99/99` passing).

---

## 4. Existing System and Proposed System

### Limitations of Manual / Disconnected Workflows
- Course files, student rosters, and assessment scores are tracked separately, increasing duplication and mismatch risk.
- No automated enforcement of prerequisites such as enrollment eligibility, single-choice answer validation, or quiz time limits.
- Reporting requires repetitive manual spreadsheet formatting and filtering.
- Role isolation and privacy between students and instructors cannot be enforced reliably without a database-backed server.

### Proposed System — Lumina LMS
- **Single Source of Truth:** One MySQL 26.10 database (`elearning_lms`) accessed strictly via Django ORM and parameterized queries.
- **Role-Isolated Portals:** Dedicated Student, Instructor, and Admin workspaces backed by `@student_required`, `@instructor_required`, `@admin_required`, and object-level ownership helpers (`check_can_manage_course_assessments`).
- **Centralized Service Layer:** Business logic for enrollment progress, MCQ grading, quiz deadlines, assignment grading, analytics, and Excel generation resides in reusable Python service modules rather than duplicated inside views.
- **Built-In Analytics & Reporting:** Direct ORM-to-Pandas/NumPy pipelines feed both animated dashboards and downloadable OpenPyXL `.xlsx` reports.

---

## 5. Technology Stack

All versions below were verified directly inside the project virtual environment (`venv`).

| Layer / Purpose | Technology | Verified Version | Role in Lumina LMS |
| :--- | :--- | :--- | :--- |
| **Language** | Python | `3.11.9` | Core backend, business services, analytics, and testing |
| **Web Framework** | Django | `5.2.20` | MVT architecture, ORM, auth, CSRF, Admin, forms, templates, test runner |
| **Database** | MySQL Server | `26.10` | Primary relational database (`elearning_lms`, InnoDB, `STRICT_TRANS_TABLES`, `utf8mb4`) |
| **MySQL Driver** | `mysqlclient` | `2.3.2` | Native Python MySQL adapter for Django |
| **Env Config** | `python-dotenv` | `1.2.4` | Loads local MySQL credentials securely from gitignored `.env` |
| **Data Processing** | Pandas | `3.1.2` | DataFrame grouping, merging, cleaning, monthly period trend aggregation |
| **Numerical Stats** | NumPy | `2.4.6` | Safe `mean`/`median`/`min`/`max`/`std` over finite values, vectorized `np.where` |
| **Excel Reporting** | OpenPyXL | `3.1.5` | Styled multi-sheet `.xlsx` generation, frozen panes, auto-filters, formats |
| **Supporting Libs** | `asgiref`, `sqlparse`, `tzdata`, `python-dateutil`, `et_xmlfile` | `3.14.0`, `0.6.1`, `2026.6`, `4.0.0`, `2.0.0` | Django/Pandas/OpenPyXL runtime support |
| **Frontend UI** | HTML5, CSS3, JavaScript, Tailwind Play CDN | Standard web + CDN | Lumina design tokens, responsive layouts, animations, quiz runner, charts |
| **Typography & Icons** | Google Fonts (`Plus Jakarta Sans`, `Instrument Sans`, `Spline Sans Mono`), Material Symbols | CDN | Consistent Stitch visual identity |
| **Version Control** | Git / GitHub | Local repo initialized | Source control with strict `.gitignore` secret exclusion |

---

## 6. System Architecture

Lumina LMS follows Django's layered **Model–View–Template (MVT)** architecture enhanced with a dedicated **Service Layer** and **Analytics / Excel Reporting Layer**.

```mermaid
flowchart TD
    U["Browser (Student / Instructor / Admin / Visitor)"] -->|"HTTP / HTTPS + CSRF"| URLS["config/urls.py"]
    URLS -->|"Public / Auth"| CORE["core & accounts Views"]
    URLS -->|"Student Portal"| STU["courses, enrollments & assessments Views"]
    URLS -->|"Instructor Studio"| INST["courses.instructor_views & assessments.instructor_views"]
    URLS -->|"Admin Console"| ADM["core.admin_views"]
    URLS -->|"Analytics & Exports"| AN["analytics.views & reports_excel.views"]

    STU & INST & ADM & CORE --> PERM["core/permissions.py (RBAC & Ownership)"]
    STU & INST & ADM --> SVC["Service Layer (enrollments/services.py, assessments/services.py)"]
    AN --> ANSVC["analytics/services.py (Pandas + NumPy)"]
    ANSVC --> XLS["reports_excel/builders.py (OpenPyXL BytesIO)"]

    SVC & ANSVC --> ORM["Django ORM (Parameterized SQL)"]
    ORM --> DB[("MySQL 26.10 — elearning_lms (24 Tables)")]
```

### Architectural Layers
1. **Presentation Layer (`templates/`, `static/`):** Shared base templates (`base.html`, `base_public.html`, `base_dashboard.html`), role-specific sidebars, reusable partials, `static/css/lumina.css`, and `static/js/lumina.js` with `prefers-reduced-motion` support.
2. **Routing & Security Layer (`config/urls.py`, `core/permissions.py`):** Explicit namespaces (`core`, `accounts`, `courses`, `enrollments`, `assessments`, `instructor`, `admin_portal`, `analytics`, `reports_excel`), CSRF middleware, POST-only state changes, and role decorators.
3. **Service Layer (`*/services.py`):** Encapsulates progress recalculation, quiz deadlines, automatic MCQ scoring, assignment grading, and Pandas/NumPy data pipelines.
4. **Data Access Layer (Django ORM):** Enforces parameterized queries (zero raw SQL), `select_related()`/`prefetch_related()` optimization, `select_for_update()` row locking, and `PROTECT`/`CASCADE`/`SET_NULL` referential integrity.
5. **Database Layer (MySQL 26.10):** 15 core MVP tables plus 9 Django framework tables.

---

## 7. Database Design

The schema matches the approved **Phase 2 design** (`documentation/DATABASE_DESIGN.md`) normalized to **Third Normal Form (3NF)**, with `enrollments.progress_percent` explicitly approved as a cached value maintained atomically via `enrollments/services.py`.

### Live MySQL Schema Summary (Verified)
- **Database:** `elearning_lms` (connected as least-privileged user `lms_user@localhost`)
- **Total Tables:** **24** (15 core LMS tables + 9 Django system tables)
- **Foreign Keys:** **32** | **Unique Constraints:** **21** | **Check Constraints:** **15** | **Applied Migrations:** **23**

### The 15 Core LMS Tables

| # | Table | App | Purpose | Key Constraints / Relationships |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `users` | `accounts` | Custom `AbstractUser` with `role` (`ADMIN`, `INSTRUCTOR`, `STUDENT`) | Unique `email`, index `(role, is_active)` |
| 2 | `user_profiles` | `accounts` | Optional phone, picture path, bio, DOB | 1-to-1 FK → `users.id` (`CASCADE`) |
| 3 | `categories` | `courses` | Course subject categories | Unique `name`, unique `slug` |
| 4 | `courses` | `courses` | Course catalog items (Draft/Published/Archived) | FK → `categories` (`PROTECT`), FK → `users` (`PROTECT`), unique `course_code`/`slug`, check `duration_hours >= 0` |
| 5 | `modules` | `courses` | Ordered curriculum sections | FK → `courses` (`CASCADE`), unique `(course, order_index)` |
| 6 | `lessons` | `courses` | `TEXT`, `VIDEO_LINK`, or `DOCUMENT` lessons | FK → `modules` (`CASCADE`), unique `(module, order_index)` |
| 7 | `enrollments` | `enrollments` | Student course enrollments & cached progress | FK → `users` (`PROTECT`), FK → `courses` (`PROTECT`), unique `(student, course)` |
| 8 | `lesson_progress` | `enrollments` | Lesson completion state & `last_accessed_at` | FK → `enrollments` (`CASCADE`), FK → `lessons` (`PROTECT`), unique `(enrollment, lesson)` |
| 9 | `quizzes` | `assessments` | Course/module quizzes, limits, availability | FK → `courses` (`CASCADE`), nullable FK → `modules` (`SET_NULL`), check `pass_percent` 0–100 & `max_attempts >= 1` |
| 10 | `questions` | `assessments` | Single-choice MCQ prompts | FK → `quizzes` (`CASCADE`), unique `(quiz, order_index)`, check `points > 0` |
| 11 | `question_options` | `assessments` | Choices per question (`is_correct` boolean) | FK → `questions` (`CASCADE`), model-enforced single correct option |
| 12 | `quiz_attempts` | `assessments` | Attempt timestamps & score snapshots | FK → `quizzes` (`PROTECT`), FK → `users` (`PROTECT`), unique `(quiz, student, attempt_number)` |
| 13 | `quiz_responses` | `assessments` | Selected answer & grading snapshots | FK → `quiz_attempts` (`CASCADE`), FK → `questions`/`question_options` (`PROTECT`), unique `(attempt, question)` |
| 14 | `assignments` | `assessments` | Coursework tasks, max marks, due dates | FK → `courses` (`CASCADE`), nullable FK → `modules` (`SET_NULL`), check `max_marks > 0` |
| 15 | `submissions` | `assessments` | Student submissions, `is_late`, marks, feedback | FK → `assignments`/`users` (`PROTECT`), unique `(assignment, student)`, index `(assignment, status)` |

*(Plus 9 Django system tables: `django_migrations`, `django_content_type`, `auth_permission`, `auth_group`, `auth_group_permissions`, `users_groups`, `users_user_permissions`, `django_admin_log`, `django_session`.)*

---

## 8. Module Descriptions

| # | Module | Status | Key Capabilities |
| :---: | :--- | :---: | :--- |
| 1 | **Public Website** (`core`, `courses`) | Implemented | Home, About, CSRF-protected Contact Form (no DB persistence), live Course Catalog with search/category/level filters & pagination, Course Details |
| 2 | **Authentication & User Management** (`accounts`) | Implemented | Email/username login, remember-me, student-only public registration, POST-only logout, profile edit, password change, open-redirect guard |
| 3 | **Student Portal** (`enrollments`, `assessments`) | Implemented | Dashboard with live KPIs & Continue Learning, My Courses, enrollment, Lesson Player with completion toggle, Quizzes, Results, Assignments |
| 4 | **Course Management** (`courses`) | Implemented | Instructor Course CRUD, Draft/Publish toggle, Module & Lesson CRUD, unique-constraint-safe reordering (`module_move`, `lesson_move`) |
| 5 | **Enrollment & Learning Progress** (`enrollments`) | Implemented | Active/Completed/Dropped status, duplicate block, centralized `set_lesson_completion()` & `recalculate_progress()` with `Decimal` arithmetic |
| 6 | **Quiz & Assessment Management** (`assessments`) | Implemented | Quiz CRUD, single-choice MCQ editor (2–4 options, 1 correct), pre-submit `is_correct` secrecy, auto-grading, **server-side timer enforcement** |
| 7 | **Assignment & Submission Management** (`assessments`) | Implemented | Assignment CRUD, text + reference link submission, `is_late` snapshot, grading queue, `grade_submission()` with feedback *(binary upload deferred)* |
| 8 | **Instructor Portal** (`courses.instructor_*`, `assessments.instructor_*`) | Implemented | Stitch-aligned dashboard, animated bar chart, live activity feed, student roster/progress detail, strict cross-instructor isolation (`403`) |
| 9 | **Admin Portal** (`core.admin_*`) | Implemented | `/admin-portal/` dashboard (8 KPIs, charts, activity), User/Role/Status management with self/last-admin/superuser guards, Category CRUD (safe delete), Course/Enrollment/Assessment oversight, Django `/admin/` preserved |
| 10 | **Analytics** (`analytics`) | Implemented | `/admin-portal/analytics/` powered by Pandas & NumPy, validated date/course/instructor/student/assessment filters, trend & ranking charts |
| 11 | **Excel Reporting** (`reports_excel`) | Implemented | `/admin-portal/reports/` streaming 5 styled multi-sheet OpenPyXL `.xlsx` workbooks in memory with formula-injection protection |
| — | *Certificates, Notifications, Binary Uploads, SMTP Reset, Audit Log Table* | **Deferred** | Intentionally deferred outside MVP scope; documented in Section 14 |

---

## 9. System Workflows

### A. Student Registration, Enrollment & Lesson Progress

```mermaid
flowchart LR
    R["Public Register (/accounts/register/)"] -->|"Role forced: STUDENT"| L["Email Login (/accounts/login/)"]
    L -->|"Direct role redirect"| D["Student Dashboard"]
    D --> C["Browse Catalog & Course Details"]
    C -->|"POST + CSRF"| E["enrollments.enroll"]
    E --> P["Lesson Player"]
    P -->|"POST toggle_lesson"| S["set_lesson_completion() + recalculate_progress()"]
    S -->|"100%"| DONE["Enrollment Status = COMPLETED"]
```

### B. Quiz Attempt, Server-Side Timer & Auto-Grading

```mermaid
flowchart LR
    QD["Quiz Instructions"] -->|"POST quiz_start"| SA["start_quiz_attempt()"]
    SA --> QT["Interactive MCQ Runner (is_correct hidden)"]
    QT -->|"POST quiz_submit (single server timestamp)"| CHK{"now <= deadline?"}
    CHK -->|"Yes"| GR["record_quiz_response() + submit_quiz_attempt()"]
    CHK -->|"No (Expired)"| FIN["Drop late answers + finalize_expired_attempt()"]
    GR --> RES["Quiz Result & Answer Review"]
    FIN --> RES
```

### C. Assignment Submission, Grading & Excel Reporting

```mermaid
flowchart LR
    A["Instructor Creates & Publishes Assignment"] --> S["Student Submits Text / Link (is_late snapshot)"]
    S --> Q["Instructor Grading Queue"]
    Q -->|"grade_submission() (marks + feedback)"| V["Student Views Grade & Feedback"]
    V --> AN["analytics/services.py (Pandas + NumPy)"]
    AN --> XL["reports_excel/builders.py (OpenPyXL .xlsx Stream)"]
```

---

## 10. User Roles and Permissions

Access control is enforced exclusively on the server using decorators in `core/permissions.py` and object-level checks in `assessments/services.py`:

| Capability | Anonymous | STUDENT | INSTRUCTOR | ADMIN |
| :--- | :---: | :---: | :---: | :---: |
| Public Pages (`/`–`/courses/<slug>/`) | Allow | Allow | Allow | Allow |
| Student Portal (`/student/...`) | `302` Login | Allow (own data) | `403` | `403` |
| Instructor Portal (`/instructor/...`) | `302` Login | `403` | Allow (own courses) | Allow (all courses) |
| Admin Portal (`/admin-portal/...`) | `302` Login | `403` | `403` | Allow |
| Analytics & Excel Exports | `302` Login | `403` | `403` | Allow |
| Django `/admin/` | Login | Denied | Denied | Staff / Superuser |

Additional safeguards include:
- Public registration **always** forces `role = STUDENT`.
- `InstructorCourseForm` omits `instructor`; ownership is assigned server-side from `request.user`.
- Cross-instructor course/module/lesson/student/quiz/submission access raises HTTP `403`.
- Students cannot access another student's attempts, results, or submissions.
- Admins cannot deactivate/demote themselves or remove the last active `ADMIN`; non-superuser admins cannot modify superuser accounts.

---

## 11. Analytics and Excel Reporting

### Pandas & NumPy Usage (`analytics/services.py`)
- **Input Validation:** `parse_analytics_filters()` validates dates, ranges (`date_from <= date_to`), IDs, and `assessment_type` without crashing.
- **Pandas (`3.1.2`):** Timezone-safe monthly enrollment trends (`pd.to_datetime(..., utc=True).dt.tz_convert(None).dt.to_period('M')`), `groupby().agg()`, relational `merge()` across courses/enrollments/lesson completions/attempts/submissions, and export-ready DataFrames.
- **NumPy (`2.4.6`):** `safe_numeric_stats()` (`mean`, `median`, `min`, `max`, `std` ignoring `NaN`/`inf`), `safe_round()`, and vectorized safe division (`np.where`) preventing divide-by-zero errors.

### OpenPyXL Excel Workbooks (`reports_excel/builders.py`)
All 5 workbooks stream directly in memory (`io.BytesIO`, never written to disk) with Lumina navy headers (`#14213D`), zebra striping (`#F8FAFC`), frozen panes (`A5`), auto-filters, auto-fitted column widths, number formats, safe filenames, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, and **CWE-1236 formula-injection sanitization** (`sanitize_excel_value()`):

| Report Key | Worksheets |
| :--- | :--- |
| `platform_overview` | `Executive Summary`, `Course Snapshot`, `Enrollment Trends` |
| `student_performance` | `Summary`, `Student Performance` |
| `course_performance` | `Summary`, `Course Performance` |
| `instructor_performance` | `Summary`, `Instructor Performance` |
| `assessment_report` | `Summary`, `Quiz Summary`, `Quiz Attempts`, `Assignment Summary`, `Assignment Submissions` |

---

## 12. Testing and Quality Assurance

All automated tests run against an isolated in-memory SQLite database so the MySQL database (`elearning_lms`) stays completely clean (0 synthetic rows).

- **Django System Check:** `python manage.py check` → **`System check identified no issues (0 silenced).`**
- **Latest Full Test Suite (Stage 9 Verified):** **`Ran 99 tests in 194.067s — OK`** (`0` skipped, `0` failures, `0` errors)

| Test Module | Tests Passed | Coverage Focus |
| :--- | :---: | :--- |
| `core.test_integration` | **4 / 4** | Full Admin→Instructor→Student→Quiz→Assignment→Analytics→Excel lifecycle, 4-role matrix, open-redirect/profile consistency, `CaptureQueriesContext` bounds |
| `analytics.tests` | **4 / 4** | Overview KPIs, NumPy `NaN`/`inf` safety, Pandas DataFrames/trends, invalid/empty filters, RBAC |
| `reports_excel.tests` | **4 / 4** | Formula-injection defense, safe filenames, all 5 OpenPyXL workbooks validated, empty exports, RBAC/404 |
| `core.tests` | **15 / 15** | Public pages, ContactForm/CSRF, Admin Console RBAC, self/last-admin/superuser guards, safe Category delete |
| `courses.tests` | **14 / 14** | Models/constraints, Instructor CRUD, server-side ownership, safe reordering, MCQ privacy, grading `403` |
| `assessments.tests` | **27 / 27** | Quiz/Assignment models, auto-grading snapshots, Student Portal views, **8 server-side timer tests** |
| `enrollments.tests` | **14 / 14** | Enrollment rules, `Decimal` progress recalculation, zero-lesson safety, Lesson Player & RBAC |
| `accounts.tests` | **17 / 17** | Custom User/Profile models, hashing, auth/profile views, CSRF, redirects, role decorators |
| **Total** | **99 / 99** | *(Code-coverage percentage tool is not installed; no percentage claimed.)* |

- **Live HTTP Verification:** 29 routes probed against `runserver` connected to MySQL (`/` & static assets `200`, all 18 protected portal/analytics/report endpoints `302` → login, `/admin/` `302` → admin login, unknown route `404`).
- **Static Security Audit:** Zero `mark_safe`, `raw()`, `extra()`, `cursor.execute()`, `@csrf_exempt`, `eval()`, `exec()`, `|safe`, `autoescape off`, `document.write`, or `innerHTML` in templates.

*(Note: Visual browser automation / screenshot capture was not executed because no headless browser / Playwright tool is installed in this environment.)*

---

## 13. Results and Conclusion

Lumina LMS delivers a complete, tested, role-based E-Learning Course and Learning Management System built across 10 structured stages. All core workflows—public discovery, secure authentication, student learning and lesson tracking, timed server-enforced MCQ quizzes, assignment submission and grading, instructor course/curriculum authoring, custom platform administration, Pandas/NumPy analytics, and OpenPyXL Excel reporting—are integrated and verified with **99/99 passing automated tests** and **zero system-check warnings**.

The project demonstrates practical, production-aligned internship skills across **Python**, **Django**, **MySQL**, **SQL/ORM**, **Pandas**, **NumPy**, **OpenPyXL**, **security engineering**, and **responsive frontend integration**.

---

## 14. Limitations and Future Enhancements

1. **Binary File Uploads:** `Course.thumbnail_path`, `Lesson.attachment_path`, and `Submission.file_path` currently store string paths/URLs. Adding `MEDIA_ROOT`, Pillow validation, and safe file storage requires schema/settings approval.
2. **SMTP Email & Password Reset:** `/accounts/forgot-password/` shows an informational page until SMTP credentials are configured in `.env`.
3. **Immutable Audit Log Table:** Recent activity merges existing record timestamps; a dedicated append-only audit log requires a future migration.
4. **In-App Notifications & Certificates:** Deferred out of MVP scope per approved Phase 2 decisions.
5. **Scheduled / Stored Excel Exports:** Reports stream in memory only; archiving generated files requires approved storage rules.
6. **Scoped Instructor / Student Reports:** Current analytics and `.xlsx` exports are `ADMIN`-only; role-scoped exports can be added as a future enhancement.
7. **Browser Visual / E2E Automation & Screenshots:** Automated Playwright/Selenium visual testing was not run in this environment; manual screenshots can be captured using the checklist in `TESTING_REPORT.md` / `PRESENTATION_OUTLINE.md`.
8. **Production Hardening:** Configure `DEBUG=False`, environment-backed `SECRET_KEY`, `ALLOWED_HOSTS`, HTTPS, Whitenoise/reverse proxy static serving, and a production WSGI server (e.g., Gunicorn) before public deployment.

---

## 15. References

1. **Python Documentation:** https://docs.python.org/3.11/
2. **Django 5.2 Documentation:** https://docs.djangoproject.com/en/5.2/
3. **MySQL Reference Manual:** https://dev.mysql.com/doc/
4. **Pandas Documentation:** https://pandas.pydata.org/docs/
5. **NumPy Documentation:** https://numpy.org/doc/
6. **OpenPyXL Documentation:** https://openpyxl.readthedocs.io/
7. **OWASP CSV / Formula Injection:** https://owasp.org/www-community/attacks/CSV_Injection
8. **Django Security Documentation:** https://docs.djangoproject.com/en/5.2/topics/security/
