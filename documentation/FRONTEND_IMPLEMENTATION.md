# Lumina LMS Frontend Implementation Log

## E-Learning Course and Learning Management System (LMS)

| Document Attribute | Details |
| :--- | :--- |
| **Project Title** | E-Learning Course and Learning Management System (Lumina LMS) |
| **Version** | 1.8 (Stages 1–9 Complete) |
| **Date** | December 23, 2026 |
| **Completed Stages** | Stage 1 (Design System & Shell), Stage 2 (5 Stitch Public Pages), Stage 3 (Animated Auth, Role Redirects & Profiles), Stage 4 (Full Animated Student Portal), Stage 5 (Student Quizzes, Results, Assignments & Submissions + Server-Side Quiz Timer Enforcement), Stage 6 (Full Animated Instructor Portal), Stage 7 (Custom Admin Portal), Stage 8 (Analytics & Excel Reporting), Stage 9 (Full Integration, System Testing & QA), Stage 10 (Final Documentation & Submission Package) |
| **Current Status** | Complete (Stages 1–10) |
| **Backend Status** | Zero model/migration changes — 24 MySQL tables, 0 synthetic sample rows, 99/99 tests passing |

---

## 1. Implemented Screens (Stage 2 — All 5 Stitch Public Pages)

| Page | URL | Name | View | Template | Backend Integration |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Home / Landing** | `/` | `core:home` | `core.views.home` | `templates/public/home.html` | Live published `Course` cards (`[:3]`), live `published_course_count` & `active_category_count` counters; clean empty state when DB has 0 courses |
| **About Us** | `/about/` | `core:about` | `core.views.about` | `templates/public/about.html` | Static informational page faithful to Stitch (`lumina_01` image) |
| **Contact Us** | `/contact/` | `core:contact` | `core.views.contact` | `templates/public/contact.html` | Real Django `ContactForm` (`core/forms.py`) with CSRF protection, server-side validation, inline errors, PRG redirect + toast confirmation; **no DB table created** |
| **Course Catalog** | `/courses/` | `courses:catalog` | `courses.views.catalog` | `templates/public/course_catalog.html` | Live `PUBLISHED` `Course` queryset, active `Category` filter pills, `level` dropdown, real GET search (`?q=`), pagination (`Paginator`, 9/page), clean empty states |
| **Course Details** | `/courses/<slug>/` | `courses:detail` | `courses.views.detail` | `templates/public/course_detail.html` | Live `PUBLISHED` course (404 for draft/archived/missing), ordered published `Module`s & `Lesson`s accordion, real lesson & enrollment counts, instructor `UserProfile` bio, role-aware enrollment status bar |

*(Per Decision 3: pricing/payment UI, Certificates, and notification bells were removed/deferred. Per Decision 5: no synthetic seed data was inserted into MySQL.)*

---

## 2. Shared Design System, Templates & Static Assets (Stage 1)

### Static Assets (`static/`)
- **`static/css/lumina.css`** — Lumina CSS variables (`#14213D`, `#3B82F6`, `#14B8A6`, `#F8FAFC`, `#FFFFFF`, `#0F172A`, `#64748B`, `#E2E8F0`), reusable components (`.lumina-card`, `.lumina-card-interactive`, `.lumina-btn-primary`, `.lumina-btn-secondary`, `.lumina-input`, `.lumina-badge`, `.lumina-progress-*`, `.lumina-skeleton`, `.lumina-table`, `.lumina-toast`, `.lumina-modal-panel`), keyframes, accordion chevron rotation, and `@media (prefers-reduced-motion: reduce)`.
- **`static/js/lumina.js`** — Mobile nav toggle, dashboard sidebar drawer, `IntersectionObserver` scroll-reveal, `requestAnimationFrame` stat counters (reduced-motion aware), animated progress bars, dropdown menus, modal dialogs, toast notifications (`window.LuminaToast`), server-rendered Django message auto-dismiss, and progressive catalog level filter auto-submit.
- **`static/images/stitch/`** — **15 deduplicated PNGs** (`lumina_01`–`lumina_14` deduplicated via SHA-256 from 30 content PNGs + `lumina_15_a7f52e6da660.png` extracted once from the 1.45 MB inline base64 image in Stitch).

### Templates (`templates/`)
- Base layouts: `base.html`, `base_public.html`, `base_dashboard.html`
- Shared partials: `_public_navbar.html`, `_public_footer.html`, `_sidebar_student.html`, `_sidebar_instructor.html`, `_sidebar_admin.html`, `_topbar.html`, `_messages_toast.html`, `_course_card.html`, `_pagination.html`, `_empty_state.html`
- Error pages: `403.html`, `404.html` (wired via `handler403` and `handler404` in `config/urls.py`)

### Minimal Settings / URL Changes
- `config/settings.py`: updated `TEMPLATES[0]['DIRS'] = [BASE_DIR / 'templates']` and added `STATICFILES_DIRS = [BASE_DIR / 'static']`.
- `config/urls.py`: included `core.urls`, `courses.urls`, `handler403`, and `handler404`.
- Zero model, migration, MySQL, or `.env` changes.

---

## 3. Animations Implemented

- Staggered entrance (`fadeSlideUp`: `.animate-enter`, `.delay-1`–`.delay-5`)
- Ambient hero gradient orb drift (`subtleGradientShift`: `.hero-ambient`)
- Scroll-triggered section reveal (`IntersectionObserver` on `[data-reveal]`)
- Smooth counter tick-up (`requestAnimationFrame` on `[data-counter]`)
- Animated progress bar fill (`[data-progress-width]`)
- Interactive card hover lift (`-3px` + ambient shadow) & button press micro-interaction
- Accordion chevron rotation (`details[open] > summary .lumina-chevron`)
- Toast slide-in/out (`toastSlideIn` / `toastSlideOut`), modal scale-in (`modalScaleIn`), skeleton shimmer (`skeletonShimmer`), and lesson completion pulse utility (`lessonPulse`)
- Full `prefers-reduced-motion: reduce` support in both CSS and JS

---

## 4. Verification & Test Results

- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 45 tests in 59.520s — OK`**
  - `core.tests`: **8 / 8 passed** (5 public pages, draft hiding, search/category/level filters, ContactForm validation + confirmation toast, CSRF `403` enforcement, static asset discovery, custom `404` page)
  - `accounts.tests`: **8 / 8 passed**
  - `courses.tests`: **7 / 7 passed**
  - `enrollments.tests`: **9 / 9 passed**
  - `assessments.tests`: **13 / 13 passed**
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):**
  - `/` → HTTP `200` (25,804 bytes)
  - `/about/` → HTTP `200` (18,634 bytes)
  - `/contact/` → HTTP `200` (19,868 bytes)
  - `/courses/` → HTTP `200` (17,038 bytes)
  - `/static/css/lumina.css` → HTTP `200` (9,956 bytes)
  - `/static/js/lumina.js` → HTTP `200` (11,674 bytes)
  - `/static/images/stitch/lumina_08_e437114c5c3e.png` → HTTP `200` (1,306,365 bytes)
  - `/static/images/stitch/lumina_01_136757f2bc96.png` → HTTP `200` (1,677,700 bytes)
- **MySQL integrity:** **24 tables unchanged**, `0` synthetic rows inserted (`users=0`, `categories=0`, `courses=0`, `enrollments=0`, `quizzes=0`, `assignments=0`).

---

## 5. Known Limitations & Remaining Stages

- **Sign In / Register:** Public navbar `Sign In` button currently opens a clean modal noting Stage 3 auth pages are next (with a Django Admin link for staff). It will be wired directly to `accounts:login` / `accounts:register` in Stage 3.
- **Empty catalog state:** Because MySQL intentionally has 0 synthetic rows (Decision 5), `/` and `/courses/` cleanly display Lumina empty-state cards until real courses are published.
- **External CDN dependency:** Tailwind Play CDN, Google Fonts, and Material Symbols load over HTTPS (matching the Stitch export).
- **SMTP password reset:** `/accounts/forgot-password/` shows an informational Lumina recovery page until email credentials are configured in `.env`.
- **Remaining stages:** Stage 4–5 (Student Dashboard, My Courses, Lesson Player, Quizzes, Assignments), Stage 6–7 (Instructor Dashboard, CRUD, Grading), Stage 8 (Admin Portal), Stage 9 (`analytics` & `reports_excel`).

---

## 6. Stage 3 — Authentication, Role Redirects & User Profiles

### Implemented Routes & Views

| Feature | URL | Name | Access Rule | Template |
| :--- | :--- | :--- | :--- | :--- |
| **Sign In** | `/accounts/login/` | `accounts:login` | Public (redirects if authenticated) | `templates/accounts/login.html` |
| **Student Registration** | `/accounts/register/` | `accounts:register` | Public (forces `role='STUDENT'`) | `templates/accounts/register.html` |
| **Logout** | `/accounts/logout/` | `accounts:logout` | Authenticated, **POST + CSRF only** | Redirects to `core:home` with toast |
| **Forgot Password** | `/accounts/forgot-password/` | `accounts:forgot_password` | Public (informational; SMTP deferred) | `templates/accounts/forgot_password.html` |
| **My Profile (All Roles)** | `/accounts/profile/` | `accounts:profile` | Authenticated (`base_dashboard.html` picks role sidebar) | `templates/accounts/profile.html` |
| **Change Password** | `/accounts/password/change/` | `accounts:password_change` | Authenticated (`PasswordChangeForm` + session hash preserved) | `templates/accounts/password_change.html` |
| **Role Redirect** | `/dashboard/` | `core:dashboard_redirect` | Authenticated | Redirects `STUDENT` / `INSTRUCTOR` / `ADMIN` |
| **Student Dashboard Shell** | `/student/dashboard/` | `core:student_dashboard` | `student_required` (`403` for others) | `templates/accounts/role_landing.html` |
| **Instructor Dashboard Shell** | `/instructor/dashboard/` | `core:instructor_dashboard` | `instructor_required` (`403` for Students) | `templates/accounts/role_landing.html` |
| **Admin Console Shell** | `/admin-portal/` | `core:admin_dashboard` | `admin_required` (`403` for others) | `templates/accounts/role_landing.html` |

### Forms & Security Highlights
- `PublicStudentRegistrationForm` (`Full Name`, `Email`, `Password`, `Confirm Password`) auto-generates a unique username from the email prefix and unconditionally forces `role = User.Role.STUDENT` (keeping existing `StudentRegistrationForm` intact).
- `UserLoginForm` resolves email addresses cleanly before delegating authentication to Django's built-in `AuthenticationForm`, supports `remember_me` (14-day vs. browser session), and guards `?next=` with `url_has_allowed_host_and_scheme()`.
- `UserIdentityForm` + existing `UserProfileForm` edit profile info via `UserProfile.objects.get_or_create(user=request.user)` with zero model changes.
- `LuminaPasswordChangeForm` wraps Django's `PasswordChangeForm` and calls `update_session_auth_hash()`.

### Stage 3 Animations & Micro-Interactions
- Animated split-screen mesh gradient (`authGradientFlow`: `.auth-hero-mesh`) + floating ambient orbs (`.hero-ambient`)
- Smooth page transition entrance (`pageFadeIn`: `.lumina-page-enter`) & staggered section entrances
- Sliding tab switches (`.lumina-tab-link`) between Sign In / Register and Profile / Security
- Input focus-within icon highlight & scale (`.lumina-field-icon`)
- Animated show/hide password eye toggle (`.lumina-pw-toggle`, `[data-pw-toggle]`)
- Real-time animated password strength meter (`[data-pw-strength]`, `.lumina-strength-bar`)
- Shake animation on form validation errors (`authErrorShake`: `.lumina-error-shake`)
- Button loading spinner state on submit (`[data-loading-form]`, `.lumina-spinner`)
- Dropdown/toast transitions and full `@media (prefers-reduced-motion: reduce)` compliance

### Stage 3 Test & Live Probe Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 54 tests in 81.599s — OK`** (`accounts`: 17/17, `core`: 8/8, `courses`: 7/7, `enrollments`: 9/9, `assessments`: 13/13).
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):** `/` → `200`, `/accounts/login/` → `200`, `/accounts/register/` → `200`, `/accounts/forgot-password/` → `200`, `/static/css/lumina.css` → `200`, `/static/js/lumina.js` → `200`; unauthenticated `/accounts/profile/`, `/student/dashboard/`, `/instructor/dashboard/`, `/admin-portal/` → `302` redirect to `/accounts/login/?next=...`.
- **MySQL integrity:** **24 tables unchanged**, `users = 0` rows.

---

## 7. Stage 4 — Full Animated Student Portal

### Implemented Routes, Views & Templates

| Feature | URL | Name | Access Rule | Template |
| :--- | :--- | :--- | :--- | :--- |
| **Student Dashboard** | `/student/dashboard/` | `core:student_dashboard` | `student_required` (`403` for others) | `templates/student/dashboard.html` |
| **My Courses** | `/student/courses/` | `enrollments:my_courses` | `student_required` (`403` for others) | `templates/student/my_courses.html` |
| **Enroll in Course** | `/courses/<slug>/enroll/` | `enrollments:enroll` | `student_required`, **POST + CSRF only** | Redirects to Lesson Player |
| **Lesson Player** | `/student/courses/<slug>/learn/` & `.../<lesson_id>/` | `enrollments:lesson_player`, `enrollments:lesson_player_lesson` | Enrolled `STUDENT` (`403` otherwise) | `templates/student/lesson_player.html` |
| **Toggle Lesson Complete** | `/student/lessons/<lesson_id>/toggle/` | `enrollments:toggle_lesson` | Enrolled `STUDENT`, **POST + CSRF only** | Redirects back with toast |

### Backend Services Reused (Zero Model/Migration Changes)
- `enrollments.services.recalculate_progress()` — called on enrollment and atomically during lesson completion toggles.
- `enrollments.services.set_lesson_completion()` — used exclusively to toggle completion state and timestamps.
- Live ORM queries across `Enrollment`, `LessonProgress` (including `last_accessed_at` for Continue Learning), `Course`, `Module`, `Lesson`, `Quiz`, `QuizAttempt` (`Avg('percentage')`), `Assignment`, and `Submission`.
- Strict privacy: `My Courses` queries strictly `student=request.user`; Lesson Player & Toggle return HTTP `403` for non-enrolled students or lessons outside the enrolled course; Draft courses return `404`.

### Animations Implemented Across Student Pages
- Animated mesh gradient hero banner (`.auth-hero-mesh` + `.hero-ambient` orbs) with Stitch 3D orbital artwork (`lumina_14_defd594e02bb.png`)
- Staggered card & section entrances (`.animate-enter`, `.delay-1`–`.delay-3`, `[data-reveal]` scroll reveals)
- Animated KPI stat counters (`[data-counter]`: Enrolled, Completed, Lessons Completed, Average Quiz Score)
- Animated gradient progress bars (`[data-progress-width]`) across Dashboard, My Courses, Course Details, and Lesson Player
- Course card hover lifts (`.lumina-card-interactive`), loading submit spinners (`[data-loading-form]`), lesson completion pulse (`.lumina-complete-pulse`), animated accordions, toast notifications, and full `prefers-reduced-motion` support

### Stage 4 Verification & Test Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 59 tests in 82.054s — OK`**
  - `enrollments.tests`: **14 / 14 passed** (9 existing + 5 new Stage 4 end-to-end tests covering dashboard empty state & RBAC, enrollment/duplicate/draft `404`, My Courses privacy/search/status filter, Lesson Player access control/navigation/completion/reopen, and CSRF `403` enforcement)
  - `accounts.tests`: **17 / 17 passed**
  - `core.tests`: **8 / 8 passed**
  - `courses.tests`: **7 / 7 passed**
  - `assessments.tests`: **13 / 13 passed**
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):** `/`, `/courses/`, `/accounts/login/`, `/static/images/stitch/lumina_14_defd594e02bb.png` → `HTTP 200`; unauthenticated `/student/dashboard/`, `/student/courses/`, `/student/courses/test/learn/` → `HTTP 302` to `/accounts/login/?next=...`.
- **MySQL integrity:** **24 tables unchanged**, `0` synthetic rows (`users=0`, `courses=0`, `enrollments=0`, `lesson_progress=0`).

### Deferred / Remaining
- Certificates, notifications, Instructor Portal (Stages 6–7), Admin Portal (Stage 8), and `analytics`/`reports_excel` (Stage 9) remain deferred.

---

## 8. Stage 5 — Student Quizzes, Results, Assignments & Submissions

### Implemented Routes, Views & Templates

| Feature | URL | Name | Access Rule | Template |
| :--- | :--- | :--- | :--- | :--- |
| **Quiz Listing** | `/student/quizzes/` | `assessments:quiz_list` | `student_required` (`403` for others) | `templates/student/quizzes_list.html` |
| **Quiz Instructions** | `/student/quizzes/<pk>/` | `assessments:quiz_detail` | Enrolled `STUDENT` (`403` unenrolled, `404` draft) | `templates/student/quiz_detail.html` |
| **Start Quiz** | `/student/quizzes/<pk>/start/` | `assessments:quiz_start` | Enrolled `STUDENT`, **POST + CSRF only** (`404` draft) | Redirects to `quiz_take` |
| **Interactive Quiz Runner** | `/student/attempts/<attempt_id>/` | `assessments:quiz_take` | Owning `STUDENT` (`403` others; redirects to result if submitted) | `templates/student/quiz_take.html` |
| **Submit & Grade Quiz** | `/student/attempts/<attempt_id>/submit/` | `assessments:quiz_submit` | Owning `STUDENT`, **POST + CSRF only** | Redirects to `quiz_result` |
| **Quiz Results & Review** | `/student/attempts/<attempt_id>/result/` | `assessments:quiz_result` | Owning `STUDENT`, submitted only (`403` others) | `templates/student/quiz_result.html` |
| **Assignment Listing** | `/student/assignments/` | `assessments:assignment_list` | `student_required` (`403` for others) | `templates/student/assignments_list.html` |
| **Assignment Details** | `/student/assignments/<pk>/` | `assessments:assignment_detail` | Enrolled `STUDENT` (`403` unenrolled, `404` draft) | `templates/student/assignment_detail.html` |
| **Submit Assignment** | `/student/assignments/<pk>/submit/` | `assessments:assignment_submit` | Enrolled `STUDENT`, **POST + CSRF only** (`404` draft) | Redirects back with toast |

### Backend Forms, Services & Wiring
- **New form (`assessments/forms.py`):** `AssignmentSubmissionForm` (`submission_text`, optional `file_path` string matching `Submission.file_path`, rejecting empty submissions).
- **Existing services reused (zero model/migration changes):** `ensure_enrolled_student`, `is_quiz_available`, `get_student_safe_quiz_questions`, `start_quiz_attempt`, `record_quiz_response`, `submit_quiz_attempt`, `submit_assignment`.
- **URL wiring:** Added `assessments/urls.py` (namespace `assessments`) and included it in `config/urls.py`.
- **Navigation updates:** Wired live `My Quizzes` and `Assignments` links in `templates/partials/_sidebar_student.html`, and linked Recent Quiz Results, Upcoming Assignments, and Upcoming Quizzes cards on `templates/student/dashboard.html` directly to their Stage 5 views.

### Security & Integrity Highlights
- `quiz_take` renders exclusively from `get_student_safe_quiz_questions()`, guaranteeing `is_correct` is never exposed before submission.
- `quiz_submit` ignores any client-submitted `score_obtained`, `percentage`, `passed`, or `is_correct` fields, validates every option belongs to its matching question, drops forged cross-question option IDs safely, records responses via `record_quiz_response()`, and grades atomically via `submit_quiz_attempt()`.
- `quiz_start`, `quiz_submit`, and `assignment_submit` require `POST` + valid CSRF token (`405` on GET, `403` without CSRF).
- Draft quizzes/assignments return `404`; unenrolled students receive `403`; accessing another student's quiz attempt, quiz result, or assignment submission is blocked (`403` / isolated query).
- Note: `assessments.views.quiz_start` was aligned to filter `is_published=True` for consistent `404` behavior on unpublished quizzes.

### Stage 5 Animations & Micro-Interactions
- Added keyframes & components in `static/css/lumina.css`: `questionEnter`, `timerPulse`, `scorePopIn`, `.quiz-question-panel`, `.quiz-option-card`, `.quiz-option-input:checked + .quiz-option-card`, `.quiz-nav-pill` (`.is-answered`, `.is-current`), `.timer-warning`, and `.result-score-badge` — all respected under `@media (prefers-reduced-motion: reduce)`.
- Added `initQuizRunner()` in `static/js/lumina.js`: single-question deck transitions, Previous/Next buttons, question navigator pill jumper, live answered counter & progress bar, dynamic confirmation modal summary, and server-anchored countdown timer (`data-remaining-seconds`) with `.timer-warning` at ≤ 60 seconds and auto-submit at 0.
- Staggered card entrances, animated KPI score counter (`[data-counter]`), submission loading spinner (`[data-loading-form]`), error shake (`.lumina-error-shake`), ambient hero mesh gradient, toast feedback, and responsive grid layouts.

### Stage 5 Verification & Test Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 65 tests in 93.557s — OK`**
  - `assessments.tests`: **19 / 19 passed** (13 existing model/service tests + 6 new Stage 5 end-to-end tests covering quiz list/filtering/RBAC/empty state, quiz detail/draft `404`/unenrolled `403`, quiz start POST-only/empty/expired guards, interactive runner/`is_correct` secrecy/cross-question drop/forged-score immunity/auto-grading/double-submit/attempt-limit/privacy, assignment list/detail/empty/overdue/late/duplicate/privacy/graded feedback, and CSRF `403` checks across all 3 POST endpoints)
  - `enrollments.tests`: **14 / 14 passed**
  - `courses.tests`: **7 / 7 passed**
  - `accounts.tests`: **17 / 17 passed**
  - `core.tests`: **8 / 8 passed**
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):** `/` → `HTTP 200` (23,825 bytes), `/static/css/lumina.css` → `HTTP 200` (14,946 bytes), `/static/js/lumina.js` → `HTTP 200` (19,120 bytes); unauthenticated `/student/quizzes/`, `/student/assignments/`, `/student/attempts/1/`, `/student/attempts/1/result/`, `/student/quizzes/1/`, `/student/assignments/1/` → `HTTP 302` redirect to `/accounts/login/?next=...`.
- **MySQL & Backup Integrity:** **24 tables intact**, all **15 MVP tables at 0 rows** (`users=0`, `courses=0`, `enrollments=0`, `quizzes=0`, `assignments=0`, `submissions=0`); `backups/elearning_lms_pre_custom_user.sql` (`14,358` bytes), `PRD.md` (`65,332` bytes), `DATABASE_DESIGN.md` (`55,500` bytes), and `PHASE2_DECISIONS.md` (`13,030` bytes) unchanged.

### Known Limitations & Deferred Functionality
- **Assignment file uploads:** `Submission.file_path` is a `CharField(max_length=255)` (not a `FileField`) and `MEDIA_ROOT` is not yet configured, so binary file uploads are deferred; students can submit text and an optional URL/path reference.
- **Browser animation testing:** CSS/JS animation hooks, DOM structure, and reduced-motion rules are implemented and verified in server responses, but live headless-browser visual/motion testing was not executed in this environment.
- **Quiz time-limit expiration (remediated in v1.4):** Now strictly enforced server-side from persisted database fields (`QuizAttempt.started_at`, `Quiz.time_limit_minutes`, and `Quiz.available_until`). See Section 9 below.
- **Deferred stages:** Instructor Portal (Stages 6–7), Admin Portal (Stage 8), Certificates, notifications, and `analytics`/`reports_excel` (Stage 9).

---

## 9. Stage 5 Remediation — Server-Side Quiz Timer Enforcement

### Why No Schema Change Was Needed
Existing persisted database fields provide authoritative server-side deadline enforcement with zero model or migration changes:
- `Quiz.time_limit_minutes` (`PositiveIntegerField`, nullable)
- `Quiz.available_until` (`DateTimeField`, nullable)
- `QuizAttempt.started_at` (`DateTimeField(auto_now_add=True)`)
- `QuizAttempt.submitted_at` (`DateTimeField`, nullable)

### Service-Layer Helpers Added (`assessments/services.py`)
- **`get_attempt_deadline(attempt)`:** Computes the effective deadline strictly from `started_at + timedelta(minutes=time_limit_minutes)` and `quiz.available_until`, returning the earlier timestamp when both exist (or `None` if untimed and open-ended).
- **`is_attempt_expired(attempt, at_time=None)`:** Returns `True` strictly after the deadline (`now > deadline`). Submissions received before or exactly at the deadline (`now == deadline`) remain valid.
- **`get_attempt_remaining_seconds(attempt, at_time=None)`:** Ceiling-rounds remaining seconds for the read-only browser countdown so `0` appears only once the deadline is reached.
- **`_grade_and_close_attempt(locked_attempt, submitted_at)`:** Shared atomic grading helper keeping automatic MCQ scoring and snapshot fields consistent across on-time and expired finalization.
- **`finalize_expired_attempt(attempt, at_time=None)`:** Row-locked, idempotent finalization that grades **only** responses persisted on the server before expiration and rejects calls on non-expired attempts.
- **Hardened existing services:**
  - `record_quiz_response()` locks the attempt row (`select_for_update()`) and rejects responses after expiration with `ValidationError`.
  - `submit_quiz_attempt()` rejects submissions after expiration with `ValidationError` (and checks `is_quiz_available()`).
  - `start_quiz_attempt()` commits finalization of any expired open attempts *before* checking `max_attempts`, preventing expired attempts from staying orphaned or bypassing attempt limits (even when `ValidationError` is raised).

### View-Layer Enforcement (`assessments/views.py`)
- **`quiz_submit` (POST):** Captures a single server timestamp (`now = timezone.now()`) and acquires `select_for_update()` on the attempt inside `transaction.atomic()`. If `is_attempt_expired(attempt, now)` is `True`, all newly POSTed late answers are dropped/ignored, the attempt is safely finalized using only pre-deadline server-persisted responses, and the student is redirected to `quiz_result` with a warning toast. Client-submitted `remaining_seconds`, `started_at`, `submitted_at`, `deadline`, `client_time`, `score_obtained`, `percentage`, `passed`, and `is_correct` values are completely ignored.
- **`quiz_take` (GET):** Refreshing never extends the deadline; remaining time is recomputed from `attempt.started_at`, and refreshing an expired attempt auto-finalizes it and redirects straight to `quiz_result`.
- **`quiz_detail` & `quiz_list` (GET):** Automatically finalize expired open attempts belonging strictly to `request.user` so status badges, review links, and attempt counts remain accurate.

### Remediation Verification & Test Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 73 tests in 113.664s — OK`**
  - `assessments.tests`: **27 / 27 passed** (13 existing model/service + 6 Stage 5 view/RBAC/CSRF + 8 new `QuizServerSideTimerEnforcementTests` covering before deadline, exact deadline boundary, post-deadline service rejection, `available_until` capping, browser timer/timestamp tampering & late-answer rejection, incomplete expired attempt grading & idempotent double-submit, page-refresh countdown decay & auto-finalization, attempt-limit consumption, and RBAC/privacy preservation)
  - `enrollments.tests`: **14 / 14 passed**
  - `courses.tests`: **7 / 7 passed**
  - `accounts.tests`: **17 / 17 passed**
  - `core.tests`: **8 / 8 passed**
- **MySQL & Backup Integrity:** Connected as `lms_user@localhost` on `elearning_lms`; **24 tables intact**, all **15 MVP tables at 0 rows**. Protected file sizes unchanged (`elearning_lms_pre_custom_user.sql`: `14,358` bytes, `PRD.md`: `65,332` bytes, `DATABASE_DESIGN.md`: `55,500` bytes, `PHASE2_DECISIONS.md`: `13,030` bytes).

---

## 10. Stage 6 — Full Animated Instructor Portal

### Implemented Routes, Views & Templates (`instructor:` namespace at `/instructor/`)

| Area | Route(s) | Views | Template(s) |
| :--- | :--- | :--- | :--- |
| **Dashboard** | `/instructor/dashboard/` (`core:instructor_dashboard`) | `courses.instructor_views.dashboard` | `templates/instructor/dashboard.html` |
| **Course CRUD** | `courses/`, `courses/new/`, `courses/<pk>/`, `courses/<pk>/edit/`, `courses/<pk>/toggle-status/` | `course_list`, `course_create`, `course_detail`, `course_edit`, `course_toggle_status` | `course_list.html`, `course_form.html`, `course_detail.html` |
| **Modules** | `courses/<course_pk>/modules/new/`, `modules/<pk>/edit/`, `modules/<pk>/delete/`, `modules/<pk>/move/` | `module_create`, `module_edit`, `module_delete`, `module_move` | `module_form.html` |
| **Lessons** | `modules/<module_pk>/lessons/new/`, `lessons/<pk>/edit/`, `lessons/<pk>/delete/`, `lessons/<pk>/move/`, `lessons/<pk>/toggle-publish/` | `lesson_create`, `lesson_edit`, `lesson_delete`, `lesson_move`, `lesson_toggle_publish` | `lesson_form.html` |
| **Students & Progress** | `students/`, `students/<enrollment_pk>/` | `student_list`, `student_detail` | `student_list.html`, `student_detail.html` |
| **Quizzes & MCQs** | `quizzes/`, `quizzes/new/`, `quizzes/<pk>/`, `quizzes/<pk>/edit/`, `quizzes/<pk>/toggle-publish/`, `quizzes/<quiz_pk>/questions/new/`, `questions/<pk>/edit/`, `questions/<pk>/delete/` | `assessments.instructor_views.*` | `quiz_list.html`, `quiz_form.html`, `quiz_detail.html`, `question_form.html` |
| **Assignments & Grading** | `assignments/`, `assignments/new/`, `assignments/<pk>/edit/`, `assignments/<pk>/toggle-publish/`, `submissions/`, `submissions/<pk>/grade/` | `assessments.instructor_views.*` | `assignment_list.html`, `assignment_form.html`, `submission_list.html`, `submission_grade.html` |

### Forms, Services & Wiring
- **New forms:** `courses/instructor_forms.py` (`InstructorCourseForm`, `InstructorModuleForm`, `InstructorLessonForm`) and `assessments/instructor_forms.py` (`InstructorQuizForm`, `InstructorQuestionMCQForm`, `InstructorAssignmentForm`, `InstructorGradingForm`).
- **New URL module:** `courses/instructor_urls.py` (namespace `instructor`), included under `/instructor/` in `config/urls.py`. `core.views.instructor_dashboard` delegates directly to `courses.instructor_views.dashboard`.
- **Sidebar updated:** `templates/partials/_sidebar_instructor.html` wired to all live Instructor Studio routes with active-state highlighting (preserving Stage 3 Profile, Security, and Logout links).
- **Existing services reused (zero model/migration changes):** `assessments.services.check_can_manage_course_assessments()` (enforced on every course-, module-, lesson-, quiz-, question-, assignment-, enrollment-, and submission-scoped endpoint) and `assessments.services.grade_submission()`.
- **Safe sibling reordering:** `module_move` and `lesson_move` swap `order_index` inside `transaction.atomic()` using a temporary high index so unique ordering constraints (`uq_modules_course_order`, `uq_lessons_module_order`) never raise `IntegrityError`.
- **Safe deletions:** `module_delete`, `lesson_delete`, `question_delete`, and excess option removals catch `ProtectedError` gracefully with user-friendly messages when student records reference them.

### Security & Privacy Guarantees
- `@instructor_required` restricts every view to `INSTRUCTOR` and `ADMIN` (`STUDENT` receives `403`, unauthenticated redirects `302` to login).
- `InstructorCourseForm` omits `instructor`; course ownership is assigned unconditionally from `request.user` on creation and preserved on edit.
- Cross-instructor access to courses, modules, lessons, student rosters, enrollments, quizzes, questions, assignments, and submissions is strictly denied (`HTTP 403`).
- `InstructorQuestionMCQForm` enforces 2–4 non-empty options and exactly 1 correct answer; student-facing `quiz_take` continues to hide `is_correct` via `get_student_safe_quiz_questions()`.
- All mutating actions (`toggle-status`, `move`, `delete`, `toggle-publish`) enforce `POST` + CSRF protection.

### Animations & Stitch Visual Alignment
- Faithfully reproduces `lumina_lms_instructor_dashboard`: dark navy mesh hero banner with `lumina_11_f545b736408d.png`, 4 live animated KPI counters (`[data-counter]`), 6 quick-action tiles, My Courses card grid + dashed Create New Course card, animated vertical bar chart (`.chart-bar-track` / `.chart-bar-fill` / `initBarCharts()` driven by `IntersectionObserver` + `[data-bar-height]`), real recent activity feed, and Pending Assignments grading table (`.instructor-row-hover`).
- Full `prefers-reduced-motion: reduce` compliance in both CSS and JS.

### Stage 6 Verification & Test Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 80 tests in 124.825s — OK`**
  - `courses.tests`: **14 / 14 passed** (7 existing model tests + 7 new `InstructorPortalViewTests` covering dashboard metrics/chart hooks/empty state/RBAC, course CRUD/server ownership spoofing block/cross-instructor `403`, module & lesson CRUD/safe reordering/toggle/validation, student roster & progress privacy, quiz & MCQ CRUD/option editing/student `is_correct` secrecy, assignment grading queue/out-of-range marks/cross-instructor `403`, and CSRF `403` enforcement)
  - `assessments.tests`: **27 / 27 passed** (including all 8 Stage 5 server-side timer tests)
  - `enrollments.tests`: **14 / 14 passed**
  - `accounts.tests`: **17 / 17 passed**
  - `core.tests`: **8 / 8 passed**
- **Bug caught & fixed during testing:** Replaced 12 `.full_name` references across instructor views/templates with Django's built-in `get_full_name()` / `username` fallback (`accounts.User` extends `AbstractUser` with no custom `full_name` property).
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):** `/`, `/static/css/lumina.css`, `/static/js/lumina.js`, and `/static/images/stitch/lumina_11_f545b736408d.png` → `HTTP 200`; all 7 unauthenticated `/instructor/...` routes → `HTTP 302` redirect to `/accounts/login/?next=...`.
- **MySQL & Backup Integrity:** **24 tables intact**, all **15 MVP tables at 0 rows**; `elearning_lms_pre_custom_user.sql` (`14,358` bytes), `PRD.md` (`65,332` bytes), `DATABASE_DESIGN.md` (`55,500` bytes), and `PHASE2_DECISIONS.md` (`13,030` bytes) unchanged.

### Known Limitations & Deferred Items
- **Binary file uploads:** `Course.thumbnail_path`, `Lesson.attachment_path`, and `Submission.file_path` remain `CharField(max_length=255)` string paths until media upload storage (`MEDIA_ROOT` / Pillow) is approved.
- **Browser animation testing:** CSS/JS animation hooks and `prefers-reduced-motion` rules are implemented and verified in rendered HTML, but headless-browser visual/motion testing was not executed in this environment.
- **Out-of-scope / deferred features:** Notification bell, certificates, Excel reporting (`reports_excel`), and advanced Pandas/NumPy `analytics` remain deferred.

---

## 11. Stage 7 — Custom Admin Portal (`/admin-portal/`)

### Architecture & URL Structure (`admin_portal:` namespace under `/admin-portal/`)
Django's built-in `/admin/` remains completely untouched as a fallback. The custom Lumina Admin Console lives inside the existing `core` app (`core/admin_forms.py`, `core/admin_views.py`, `core/admin_urls.py`), mounted at `/admin-portal/` with `core:admin_dashboard` delegating to `core.admin_views.dashboard`.

| Area | Route(s) | Views | Template(s) |
| :--- | :--- | :--- | :--- |
| **Dashboard** | `/admin-portal/` (`core:admin_dashboard`) | `core.admin_views.dashboard` | `templates/admin_portal/dashboard.html` |
| **Users** | `users/`, `users/<pk>/`, `users/<pk>/edit/`, `users/<pk>/toggle-active/` | `user_list`, `user_detail`, `user_edit`, `user_toggle_active` | `user_list.html`, `user_detail.html`, `user_form.html` |
| **Categories** | `categories/`, `categories/new/`, `categories/<pk>/edit/`, `categories/<pk>/delete/` | `category_list`, `category_create`, `category_edit`, `category_delete` | `category_list.html`, `category_form.html` |
| **Courses** | `courses/`, `courses/<pk>/`, `courses/<pk>/toggle-status/` | `course_list`, `course_detail`, `course_toggle_status` | `course_list.html`, `course_detail.html` |
| **Enrollments** | `enrollments/`, `enrollments/<pk>/` | `enrollment_list`, `enrollment_detail` | `enrollment_list.html`, `enrollment_detail.html` |
| **Assessments** | `assessments/quizzes/`, `assessments/quizzes/<pk>/`, `assessments/assignments/`, `assessments/submissions/` | `quiz_list`, `quiz_detail`, `assignment_list`, `submission_list` | `quiz_list.html`, `quiz_detail.html`, `assignment_list.html`, `submission_list.html` |
| **Profile & Security** | Reuses Stage 3 `/accounts/profile/`, `/accounts/password/change/`, `/accounts/logout/` | Existing `accounts` views | Renders `_sidebar_admin.html` |

### Security & Permission Approach
- `@admin_required` protects every Admin Portal view and action (`INSTRUCTOR` and `STUDENT` receive HTTP `403`; unauthenticated visitors redirect `302` to `/accounts/login/?next=...`).
- `AdminUserUpdateForm` excludes `password`, `is_superuser`, `groups`, and `user_permissions`.
- Non-superuser `ADMIN` users cannot modify or deactivate `is_superuser=True` accounts (`HTTP 403`).
- Self-deactivation, self-demotion from `ADMIN`, and deactivating/demoting the **last active `ADMIN`** are blocked server-side.
- `category_delete` checks linked courses and catches `ProtectedError` gracefully without integrity errors.
- All state-changing actions (`user_toggle_active`, `category_delete`, `course_toggle_status`) require `POST` + valid CSRF token (`405` on GET, `403` without CSRF).
- Grading links reuse the existing `instructor:submission_grade` workflow (backed by `assessments.services.grade_submission()`), avoiding any duplicate grading implementation.

### Animations & Frontend Reuse
- Reuses `static/css/lumina.css` and `static/js/lumina.js` with zero duplicated CSS/JS: animated navy hero mesh (`.auth-hero-mesh`), 8 live KPI counters (`[data-counter]`), animated top-courses enrollment vertical bar chart (`initBarCharts()` / `[data-bar-height]`), role breakdown progress bars (`[data-progress-width]`), staggered entrances, scroll reveals, hover states (`.instructor-row-hover`), loading spinners, error shakes, toasts, and `prefers-reduced-motion` support.
- Operational dashboard queries use optimized Django ORM aggregations (`Count`, `Avg`, `Q`, `select_related`, `prefetch_related`, `Paginator`).

### Stage 7 Verification & Test Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 5 app test suites (isolated in-memory SQLite):** **`Ran 87 tests in 141.835s — OK`**
  - `core.tests`: **15 / 15 passed** (8 public + 7 new `AdminPortalViewTests` covering RBAC matrix across all 8 main routes for anon/student/instructor/admin, dashboard live KPIs & chart hooks, user filters/self-protection/superuser-guard/spoofed-`is_superuser` immunity, last-active-admin protection, category CRUD & `ProtectedError`-safe delete, cross-instructor course/enrollment/assessment oversight, and POST-only + CSRF `403` enforcement)
  - `courses.tests`: **14 / 14 passed**
  - `assessments.tests`: **27 / 27 passed**
  - `enrollments.tests`: **14 / 14 passed**
  - `accounts.tests`: **17 / 17 passed**
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):** `/` (`200`), `lumina.css` (`200`), `lumina.js` (`200`), Django `/admin/` intact (`302` → `/admin/login/?next=/admin/`), and all 8 unauthenticated `/admin-portal/...` routes (`302` → `/accounts/login/?next=...`).
- **MySQL & Backup Integrity:** Connected as `lms_user@localhost` on `elearning_lms`; **24 tables intact**, all **15 MVP tables at 0 rows**. Unchanged sizes: `elearning_lms_pre_custom_user.sql` (`14,358` bytes), `PRD.md` (`65,332` bytes), `DATABASE_DESIGN.md` (`55,500` bytes), `PHASE2_DECISIONS.md` (`13,030` bytes).

### Deferred Features & Known Limitations
- **Browser visual testing:** CSS/JS animation hooks, DOM structure, and reduced-motion rules are verified in rendered responses, but live headless-browser visual/motion testing was not executed in this environment.
- **Persistent audit log / activity table:** Recent platform activity merges existing timestamps (`User.date_joined`, `Enrollment.enrolled_at`, `Submission.submitted_at`); a dedicated immutable audit-log table requires a future schema approval.
- **Binary file uploads, certificates, notifications:** Remain deferred until approved.

---

## 12. Stage 8 — LMS Analytics & Excel Reporting (`analytics` & `reports_excel`)

### Architecture (Zero Models / Zero Migrations)
Two focused Django apps were added following the approved Phase 2 architecture (`pandas 3.1.2`, `numpy 2.4.6`, `openpyxl 3.1.5` already installed — zero new dependencies):
- **`analytics/`** — Data retrieval (Django ORM) → Pandas cleaning/grouping/merging → NumPy numerical statistics → Admin Analytics Dashboard (`/admin-portal/analytics/`).
- **`reports_excel/`** — Styled, multi-sheet OpenPyXL `.xlsx` workbooks streamed strictly in memory via `io.BytesIO` → Admin Report Center (`/admin-portal/reports/` & `/admin-portal/reports/download/<report_type>/`).

### Pandas & NumPy Implementation (`analytics/services.py`)
- **`parse_analytics_filters()`:** Validates `date_from`, `date_to` (including `date_from <= date_to`), `course`, `instructor`, `student`, and `assessment_type` (`all|quiz|assignment`) cleanly without 500 errors.
- **Pandas operations:** Monthly enrollment trend aggregation (`pd.to_datetime(..., utc=True).dt.tz_convert(None).dt.to_period('M')` compatible with Pandas 3), `groupby().agg()`, relational `merge()` across courses, enrollments, lesson completions, quiz attempts, and assignment submissions, and structured DataFrames ready for OpenPyXL exports.
- **NumPy operations:** `safe_numeric_stats()` (`mean`, `median`, `min`, `max`, `std` filtering non-finite `NaN`/`inf`), `safe_round()`, and vectorized safe-division (`np.where`) for completion rates, quiz pass rates, and assignment score percentages.

### OpenPyXL Excel Workbooks (`reports_excel/builders.py`)
All 5 reports use Lumina branding (Navy `#14213D` banners/headers, Teal/Blue accents, zebra striping `#F8FAFC`, borders `#E2E8F0`), frozen header panes (`A5`), auto-filters, auto-fitted column widths (clamped 12–48), number formats (`#,##0`, `0.0`, `0.00`, `yyyy-mm-dd hh:mm`), graceful empty-dataset rows, and safe timestamped filenames:

| Report Key | Worksheets |
| :--- | :--- |
| `platform_overview` | `Executive Summary`, `Course Snapshot`, `Enrollment Trends` |
| `student_performance` | `Summary`, `Student Performance` |
| `course_performance` | `Summary`, `Course Performance` |
| `instructor_performance` | `Summary`, `Instructor Performance` |
| `assessment_report` | `Summary`, `Quiz Summary`, `Quiz Attempts`, `Assignment Summary`, `Assignment Submissions` |

### Admin Portal Integration & Security
- Mounted `analytics.urls` at `/admin-portal/analytics/` and `reports_excel.urls` at `/admin-portal/reports/` in `config/urls.py`; registered both apps in `config/settings.py`.
- Updated `templates/partials/_sidebar_admin.html` with live `Analytics` and `Excel Reports` links and added quick buttons on `templates/admin_portal/dashboard.html`.
- Added `templates/admin_portal/analytics_dashboard.html` and `templates/admin_portal/report_center.html` reusing `lumina.css` / `lumina.js` (animated KPI counters, animated vertical bar charts, responsive filters, reduced-motion support).
- **Security:** `@admin_required` protects every analytics and export endpoint (`STUDENT` / `INSTRUCTOR` → `403`, unauthenticated → `302` login). `sanitize_excel_value()` neutralizes formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`, including after leading whitespace) while preserving genuine numeric values. Responses set `X-Content-Type-Options: nosniff` and `Cache-Control: no-store`. Password hashes and internal secrets are never exported. Generated `.xlsx` files are never saved to disk.

### Stage 8 Verification & Test Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **All 7 app test suites (isolated in-memory SQLite):** **`Ran 95 tests in 150.665s — OK`**
  - `analytics.tests`: **4 / 4 passed** (overview KPIs & NumPy NaN/inf safety, Pandas DataFrames & monthly trends, invalid/empty/assessment filters, RBAC & dashboard rendering)
  - `reports_excel.tests`: **4 / 4 passed** (formula-injection sanitization & safe filenames, all 5 multi-sheet `.xlsx` workbooks validated with `openpyxl.load_workbook()`, empty dataset exports, RBAC/404/invalid-filter redirect & password-hash secrecy)
  - `core.tests`: **15 / 15 passed**
  - `courses.tests`: **14 / 14 passed**
  - `assessments.tests`: **27 / 27 passed**
  - `enrollments.tests`: **14 / 14 passed**
  - `accounts.tests`: **17 / 17 passed**
- **Live HTTP probe (`runserver` connected to MySQL `elearning_lms`):** `/` (`200`), and all 8 unauthenticated `/admin-portal/analytics/` & `/admin-portal/reports/...` endpoints (`302` → `/accounts/login/?next=...`).
- **MySQL & Backup Integrity:** Connected as `lms_user@localhost` on `elearning_lms`; **24 tables intact**, all **15 MVP tables at 0 rows**. Unchanged sizes: `elearning_lms_pre_custom_user.sql` (`14,358` bytes), `PRD.md` (`65,332` bytes), `DATABASE_DESIGN.md` (`55,500` bytes), `PHASE2_DECISIONS.md` (`13,030` bytes).

### Deferred Features & Known Limitations
- **Browser visual testing:** Not executed in this environment (headless browser unavailable); layout classes, chart hooks, and reduced-motion rules are verified in rendered responses.
- **Persistent report archive / scheduled exports:** Generated `.xlsx` files stream strictly in memory for security hygiene (no disk storage added).
- **Instructor/Student scoped reporting:** Platform-wide analytics and Excel exports are ADMIN-only in Stage 8; scoped self-service exports can be added later if approved.
- **Data note on MySQL:** Because MySQL intentionally holds 0 synthetic rows, charts/reports render clean empty states locally until real records exist (end-to-end populated calculations and `.xlsx` files are verified by the automated test suite).

---

## 13. Stage 9 — Full LMS Integration, System Testing & Quality Assurance

### Integration Test Suite Added (`core/test_integration.py`)
Added `FullLMSIntegrationTests` (**4 comprehensive end-to-end tests**) exercising every app together inside an isolated in-memory SQLite database (zero writes to MySQL):
1. **`test_complete_lms_end_to_end_lifecycle`:** Admin creates Category → Instructor creates Draft Course (verified hidden publicly & `404` on detail) → adds 2 Modules & 2 Lessons, reorders Modules safely → publishes Course (visible publicly) → Student registers publicly (spoofed `role=ADMIN` ignored) → logs in via email (redirected directly to `/student/dashboard/`) → enrolls & completes both lessons (`50.00%` → `100.00%`, `COMPLETED`) → Instructor creates & publishes Quiz with 2 single-choice MCQs → Student takes quiz (`is_correct` hidden), submits, auto-graded `50.00%` (`passed=True`) → Instructor creates & publishes Assignment → Student submits text + link → Instructor grades `45.00/50.00` with feedback → Student views feedback → cross-portal verification confirms exact consistency across Student Dashboard, Instructor Dashboard, Admin Dashboard, Pandas/NumPy `build_platform_overview()`, and **all 5 downloaded OpenPyXL `.xlsx` workbooks**!
2. **`test_four_role_access_control_matrix`:** Verifies HTTP status codes across 11 major routes under all 4 states (`anon`, `STUDENT`, `INSTRUCTOR`, `ADMIN`).
3. **`test_open_redirect_protection_and_profile_consistency`:** Verifies `//evil.example/phish` and `https://evil.example/` `?next=` redirects are rejected and profile edits propagate immediately to Student Dashboard and Admin User List.
4. **`test_dashboard_query_counts_stay_bounded`:** Uses `CaptureQueriesContext` across 6 published courses/enrollments confirming zero runaway N+1 queries (`home <= 15`, `catalog <= 15`, `student_dashboard <= 25`, `instructor_dashboard <= 25`, `admin_dashboard <= 25`, `analytics_dashboard <= 30`).

### Static Security & Template Audit
- **Python code audit (all 7 apps):** Zero `mark_safe`, zero `raw()`, zero `extra()`, zero `cursor.execute()`, zero `@csrf_exempt`, zero `eval()` / `exec()`.
- **Template XSS audit (`templates/**/*.html`):** Zero `|safe`, zero `autoescape off`, zero `document.write`, zero `innerHTML`.

### Code-Level Improvement Applied
- **`analytics/services.py`:** Switched `build_analytics_context()` `query_string` assembly from manual `'&'.join(...)` to `urllib.parse.urlencode(filters.as_query_dict())` for proper URL encoding.
- **`core/test_integration.py`:** Aligned the login redirect assertion to `core:student_dashboard` (`/student/dashboard/`), confirming direct role-based redirect works cleanly.

### Live HTTP & MySQL Schema Verification
- **29 live routes probed (`runserver` connected to MySQL `elearning_lms`):**
  - Public pages & static assets (`/`, `/about/`, `/contact/`, `/courses/`, `/accounts/login/`, `/accounts/register/`, `/accounts/forgot-password/`, `lumina.css`, `lumina.js`) → `HTTP 200`
  - All 18 protected Student / Instructor / Admin / Analytics / Excel Report endpoints → `HTTP 302` → `/accounts/login/?next=...`
  - Django `/admin/` fallback → `HTTP 302` → `/admin/login/?next=/admin/`
  - Unknown path `/nonexistent-stage9-check/` → custom `HTTP 404`
- **MySQL 26.10 Schema Check (`elearning_lms` as `lms_user@localhost`):** `24` tables, `32` foreign keys, `21` unique constraints, `15` check constraints, `23` applied migrations, **0 non-empty MVP tables**.
- **Protected file integrity:** `backups/elearning_lms_pre_custom_user.sql` (`14,358` bytes), `PRD.md` (`65,332` bytes), `DATABASE_DESIGN.md` (`55,500` bytes), `PHASE2_DECISIONS.md` (`13,030` bytes) unchanged.

### Final Full Test Suite & System Check Results
- **`python manage.py check`:** `System check identified no issues (0 silenced).`
- **Full test suite (isolated in-memory SQLite):** **`Ran 99 tests in 194.067s — OK`** (`0` skipped, `0` failures, `0` errors)
  - `core.test_integration`: **4 / 4**
  - `analytics.tests`: **4 / 4**
  - `reports_excel.tests`: **4 / 4**
  - `core.tests`: **15 / 15**
  - `courses.tests`: **14 / 14**
  - `assessments.tests`: **27 / 27**
  - `enrollments.tests`: **14 / 14**
  - `accounts.tests`: **17 / 17**

### Browser Testing & Remaining Known Limitations
- **Automated browser visual testing / screenshots:** Not executed in this environment because no headless browser / Playwright tool is installed. Responsive classes, templates, static asset delivery, animation hooks, and `prefers-reduced-motion` rules are verified via HTTP and automated tests.
- **Deferred items unchanged:** Binary file uploads (`MEDIA_ROOT`/Pillow), SMTP password reset, persistent immutable audit-log table, scheduled/stored Excel exports, certificates, notifications, and scoped instructor/student self-service Excel exports remain deferred.
- **Local MySQL state:** Clean with `0` synthetic rows per approved Decision 5.
