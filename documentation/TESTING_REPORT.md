# Lumina LMS — Testing & Quality Assurance Report

| Attribute | Details |
| :--- | :--- |
| **Project** | Lumina LMS — E-Learning Course and Learning Management System |
| **Test Framework** | Django `DiscoverRunner` (`unittest` / `TestCase` / `Client`) |
| **Test Database** | Isolated in-memory SQLite (`:memory:`) — keeps MySQL `elearning_lms` clean |
| **Environment** | Windows 10/11, Python `3.11.9`, Django `5.2.20`, Pandas `3.1.2`, NumPy `2.4.6`, OpenPyXL `3.1.5` |
| **Latest Run Status** | **`Ran 99 tests in 194.067s — OK`** (`0` failures, `0` errors, `0` skipped) |
| **System Check** | `python manage.py check` → **`System check identified no issues (0 silenced).`** |

---

## 1. Testing Objectives

1. Verify every functional module from Stage 1 through Stage 9 operates accurately against business rules.
2. Confirm strict server-side Role-Based Access Control (RBAC), object ownership, CSRF protection, and privacy across all roles.
3. Validate authoritative server-side quiz timer enforcement and immutable grading snapshots.
4. Verify Pandas/NumPy calculations and OpenPyXL `.xlsx` workbook integrity, including formula-injection protection.
5. Verify cross-application data consistency via a full end-to-end lifecycle test.
6. Confirm bounded ORM query counts on main dashboards and catalog views.

---

## 2. Automated Test Suite Summary (Latest Verified Run — 99/99 Passed)

| App / Test Module | Count | Key Scenarios Verified |
| :--- | :---: | :--- |
| `core.test_integration` | **4** | Full end-to-end Admin→Instructor→Student→Quiz→Assignment→Analytics→Excel lifecycle; 4-role matrix across 11 routes; open-redirect & profile propagation; `CaptureQueriesContext` query bounds |
| `analytics.tests` | **4** | Platform KPIs, NumPy `NaN`/`inf`/empty handling, Pandas DataFrames & monthly period trends, invalid/future/type filters, ADMIN-only RBAC & rendering |
| `reports_excel.tests` | **4** | `sanitize_excel_value()` formula-injection defense, safe filenames, all 5 multi-sheet `.xlsx` workbooks loaded via `openpyxl.load_workbook()`, empty exports, RBAC/`404`/invalid-filter redirect, password-hash secrecy |
| `core.tests` | **15** | 5 public pages, draft hiding, catalog search/filters, `ContactForm` validation + CSRF, static asset discovery, custom `404`; Admin Portal RBAC, user filters, self/last-admin/superuser protection, safe Category delete, course/enrollment/assessment oversight, POST-only + CSRF |
| `courses.tests` | **14** | `Category`/`Course`/`Module`/`Lesson` constraints & validation; Instructor dashboard metrics/chart hooks/empty state, course CRUD + server-side ownership spoofing block, safe module/lesson reordering, student roster privacy, MCQ CRUD & `is_correct` secrecy, assignment grading `403`, CSRF |
| `assessments.tests` | **27** | Quiz/Question/Option/Attempt/Response/Assignment/Submission model & service rules; Student quiz/assignment portal, cross-question option drop, forged score immunity; **8 server-side timer tests** (before, exact deadline, post-deadline rejection, `available_until` cap, timer/timestamp tampering, incomplete expired attempt finalization, page-refresh decay, attempt-limit consumption) |
| `enrollments.tests` | **14** | Enrollment rules, duplicate prevention, `Decimal` progress recalculation, zero-lesson safety, `DROPPED` status preservation; Student dashboard, My Courses privacy/filters, Lesson Player completion & RBAC, CSRF |
| `accounts.tests` | **17** | Custom `User`/`UserProfile` models, hashing, unique email, DOB/phone validation; Login/Register/Logout/Profile/Password Change views, open-redirect defense, role redirects, CSRF |
| **TOTAL** | **99** | **100% pass rate** *(Line/branch coverage tool not installed; no coverage % claimed.)* |

---

## 3. Four-Role Access Control Matrix (Verified)

| Route | Anonymous | STUDENT | INSTRUCTOR | ADMIN |
| :--- | :---: | :---: | :---: | :---: |
| `/student/dashboard/` | `302` | `200` | `403` | `403` |
| `/student/courses/` | `302` | `200` | `403` | `403` |
| `/student/quizzes/` | `302` | `200` | `403` | `403` |
| `/student/assignments/` | `302` | `200` | `403` | `403` |
| `/instructor/dashboard/` | `302` | `403` | `200` | `200` |
| `/instructor/courses/` | `302` | `403` | `200` | `200` |
| `/instructor/submissions/` | `302` | `403` | `200` | `200` |
| `/admin-portal/` | `302` | `403` | `403` | `200` |
| `/admin-portal/users/` | `302` | `403` | `403` | `200` |
| `/admin-portal/analytics/` | `302` | `403` | `403` | `200` |
| `/admin-portal/reports/` | `302` | `403` | `403` | `200` |

---

## 4. Security & Static Code Audit Results

- **Python Code Audit (all 7 apps):** Zero `mark_safe`, `raw()`, `extra()`, `cursor.execute()`, `@csrf_exempt`, `eval()`, or `exec()`.
- **Template XSS Audit (`templates/**/*.html`):** Zero `|safe`, `autoescape off`, `document.write`, or `innerHTML`.
- **CSRF & POST-Only Verification:** Confirmed via `Client(enforce_csrf_checks=True)` across auth, contact, enroll, lesson toggle, quiz start/submit, assignment submit, instructor actions, and admin actions.
- **Excel Formula-Injection Verification:** Student name `=CMD|"/C calc"!A0` verified prefixed with `'` (`'=CMD...`) inside generated `.xlsx` cell while numbers remain genuine numeric Excel values.
- **Password Hash Secrecy:** Verified zero occurrences of `pbkdf2_sha256` across every worksheet of all 5 Excel reports.

---

## 5. Query Efficiency Bounds (Verified via `CaptureQueriesContext`)

Tested with 6 published courses and 6 enrollments in the isolated test database:

| View | Verified Upper Bound | Result |
| :--- | :---: | :---: |
| `core:home` | `≤ 15` queries | Pass |
| `courses:catalog` | `≤ 15` queries | Pass |
| `core:student_dashboard` | `≤ 25` queries | Pass |
| `core:instructor_dashboard` | `≤ 25` queries | Pass |
| `core:admin_dashboard` | `≤ 25` queries | Pass |
| `analytics:dashboard` | `≤ 30` queries | Pass |

---

## 6. Live HTTP & MySQL Verification

- **29 live routes** probed against `runserver` connected to MySQL `elearning_lms`:
  - Public pages & static assets (`/`–`/accounts/forgot-password/`, `lumina.css`, `lumina.js`) → `HTTP 200`
  - All 18 protected Student / Instructor / Admin / Analytics / Report endpoints → `HTTP 302` to `/accounts/login/?next=...`
  - Django `/admin/` fallback → `HTTP 302` to `/admin/login/?next=/admin/`
  - Unknown path → custom `HTTP 404`
- **MySQL 26.10 integrity (`elearning_lms` as `lms_user@localhost`):** `24` tables, `32` foreign keys, `21` unique constraints, `15` check constraints, `23` applied migrations, **0 non-empty MVP tables**.

---

## 7. Known Testing Limitations & Manual Screenshot Checklist

- **No headless browser automation:** Playwright/Selenium are not installed in this environment, so visual rendering, CSS animations, and live screenshots were **not** executed automatically.
- **No coverage package:** `coverage.py` is not installed; exact test counts (`99/99`) are reported instead of fabricated percentages.

### Manual Screenshot Checklist (Before Final Presentation)
1. Public Home Page (`/`) — desktop & mobile width
2. Course Catalog (`/courses/`) — showing search & category pills
3. Login & Student Registration (`/accounts/login/`, `/accounts/register/`)
4. Student Dashboard (`/student/dashboard/`) — KPI cards & Continue Learning
5. Lesson Player (`/student/courses/<slug>/learn/`) — completion button & sidebar
6. Interactive Quiz Runner (`/student/attempts/<id>/`) — progress bar & countdown timer
7. Instructor Studio (`/instructor/dashboard/`) — hero, bar chart, pending queue
8. Admin Console (`/admin-portal/`) — 8 KPIs & role distribution bars
9. Analytics Dashboard (`/admin-portal/analytics/`) — Pandas/NumPy trends & tables
10. Excel Report Center (`/admin-portal/reports/`) — 5 download cards + opened `.xlsx` sample
