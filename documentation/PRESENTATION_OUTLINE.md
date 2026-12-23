# Lumina LMS — Internship Presentation Outline (15 Slides)

> **Format Note:** `python-pptx` is not installed in the project virtual environment, so this complete editable Markdown outline is provided as the primary presentation source. Each slide includes concise bullet content and suggested visual/screenshot placement.

---

### Slide 1 — Title Slide
- **Title:** Lumina LMS – E-Learning Course and Learning Management System
- **Subtitle:** Full-Stack Role-Based LMS with Analytics & Excel Reporting
- **Submitted by:** Patel Abhi Jayeshbhai — B.Tech. in Information Technology
- **University:** Sankalchand Patel University, Visnagar, Gujarat, India
- **Internship Organization:** CS Vision | **Guide / Mentor:** Prof. Mr. Chandan Kumar
- **Internship Duration:** Six months (15 December 2026 – 15 June 2027 — *Ongoing*)
- **Submission Date:** `[Submission Date]`
- **Visual:** Lumina brand logo / Hero banner screenshot from `/`

### Slide 2 — Project Introduction
- Centralized web platform uniting course delivery, assessments, grading, and analytics.
- Three dedicated role portals: **Student**, **Instructor**, and **Admin**.
- Built across **10 structured development stages** using real relational data.
- **Visual:** High-level 3-role icon diagram (`Student • Instructor • Admin`)

### Slide 3 — Problem Statement
- Fragmented course outlines, rosters, and spreadsheets.
- Duplicate enrollments and inaccurate manual progress calculation.
- Client-only quiz timers vulnerable to manipulation and answer leaks.
- Manual, error-prone Excel reporting lacking formula-injection safeguards.

### Slide 4 — Project Objectives
- Centralize LMS operations in a secure role-based Django platform.
- Design a normalized 3NF MySQL schema with strict referential integrity.
- Enforce server-side quiz deadlines and automatic MCQ grading.
- Deliver live **Pandas / NumPy** analytics and styled **OpenPyXL** `.xlsx` reports.
- Verify everything with comprehensive automated tests (`99/99` passing).

### Slide 5 — Technology Stack
- **Backend:** Python `3.11.9`, Django `5.2.20`, `python-dotenv 1.2.4`
- **Database:** MySQL `26.10`, SQL / Django ORM, `mysqlclient 2.3.2`
- **Data & Excel:** Pandas `3.1.2`, NumPy `2.4.6`, OpenPyXL `3.1.5`
- **Frontend:** HTML5, CSS3, JavaScript, Tailwind CDN, Lumina Design System (`#14213D`, `#3B82F6`, `#14B8A6`)
- **Tooling:** Git & GitHub (strict `.gitignore` secret exclusion)

### Slide 6 — System Architecture
- Layered **Django MVT + Service Layer + Analytics/Reporting Layer**.
- Request flow: Browser → `config/urls.py` → RBAC (`core/permissions.py`) → Views → `services.py` → Django ORM → MySQL 26.10.
- Dedicated zero-model `analytics` & `reports_excel` apps reading live operational data.
- **Visual:** Mermaid architecture diagram from `FINAL_PROJECT_REPORT.md` Section 6

### Slide 7 — Database Design (3NF MySQL Schema)
- **24 Total Tables:** 15 core LMS MVP tables + 9 Django system tables.
- **Integrity:** 32 foreign keys, 21 unique constraints, 15 check constraints, 23 applied migrations.
- Key hierarchy: `Category → Course → Module → Lesson → Enrollment → LessonProgress`.
- Assessment snapshots preserve historical scores even if questions change later.
- **Visual:** Simplified ER diagram from `DATABASE_DESIGN.md`

### Slide 8 — Public Site & Authentication
- 5 responsive public pages: Home, About, Contact (CSRF, no DB table), Course Catalog (search/filters/pagination), Course Details.
- Custom `accounts.User` (`users` table) with email/username login & student-only public registration.
- Open-redirect protection, POST-only logout, password change preserving session.
- **Screenshot:** Home Page (`/`) & Login/Register screen

### Slide 9 — Student Portal
- Live KPI Dashboard & **Continue Learning** shortcut.
- My Courses with search & status filters; duplicate enrollment blocked.
- Ordered **Lesson Player** with centralized `recalculate_progress()` (`Decimal` math).
- Interactive MCQ **Quiz Runner** with server-anchored timer & post-submission review.
- Assignments with `is_late` tracking, status badges, grades, and feedback.
- **Screenshot:** Student Dashboard (`/student/dashboard/`) & Quiz Runner

### Slide 10 — Instructor Studio
- Course CRUD with server-side ownership assignment (`request.user`) & Draft/Publish toggle.
- Module & Lesson CRUD with unique-constraint-safe reordering (`Up / Down`).
- Single-choice MCQ Builder (2–4 options, strictly 1 correct; `is_correct` hidden from students).
- Privacy-scoped student roster & assignment **Grading Queue** (`grade_submission()`).
- Strict cross-instructor isolation (`HTTP 403`).
- **Screenshot:** Instructor Dashboard (`/instructor/dashboard/`) & Course Builder

### Slide 11 — Custom Admin Portal
- Dedicated `/admin-portal/` console (**Django `/admin/` preserved as fallback**).
- 8 live KPI counters, enrollment bar chart, role breakdown bars, and live activity feed.
- User management with self-deactivation, self-demotion, last-admin, and superuser guards.
- Category CRUD with `ProtectedError`-safe deletion.
- Cross-instructor Course, Enrollment, Quiz, Assignment & Submission oversight.
- **Screenshot:** Admin Console (`/admin-portal/`)

### Slide 12 — Analytics & Excel Reporting
- **Pandas `3.1.2`:** Monthly enrollment trends (`to_period('M')`), `groupby().agg()`, DataFrame merges.
- **NumPy `2.4.6`:** Safe `mean`/`median`/`min`/`max`/`std` (`np.isfinite`) & vectorized `np.where` ratios.
- **OpenPyXL `3.1.5`:** 5 multi-sheet `.xlsx` workbooks streamed via `io.BytesIO`:
  - Platform Overview, Student Performance, Course Performance, Instructor Performance, Assessment Report.
- Styled navy banners, frozen panes, auto-filters, number formats, **formula-injection protection**.
- **Screenshot:** Analytics Dashboard (`/admin-portal/analytics/`) & Excel Report Center

### Slide 13 — Security & Testing Highlights
- Static audit: zero raw SQL, zero `mark_safe`/`|safe`, zero `@csrf_exempt`.
- Server-side quiz timer enforcement (`now <= deadline`, late answers dropped, `select_for_update()`).
- **99 / 99 Automated Tests Passing** (`0` failures, `0` skipped, `0` system-check issues).
- **29 Live HTTP Routes** verified; bounded query counts confirmed via `CaptureQueriesContext`.
- **Visual:** Clean summary table of test counts per app

### Slide 14 — Limitations & Future Enhancements
- **Deferred:** Binary file uploads (`MEDIA_ROOT`/Pillow), SMTP password reset, immutable audit log table, notifications, certificates, stored/scheduled exports, role-scoped self-service reports.
- **Testing note:** Headless browser visual screenshots not executed in this environment; manual capture checklist provided.
- **Deployment roadmap:** `DEBUG=False`, env `SECRET_KEY`, HTTPS, Gunicorn, reverse proxy static files.

### Slide 15 — Conclusion & Thank You
- Delivered a secure, integrated, tested full-stack LMS ready for internship submission.
- Demonstrated practical mastery of **Python, Django, MySQL, SQL, Pandas, NumPy, and OpenPyXL**.
- **Questions & Live Demo** — Patel Abhi Jayeshbhai | Sankalchand Patel University | CS Vision | `[Email / GitHub Link]`
