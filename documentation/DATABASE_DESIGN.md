# Database Design and MVP Architecture Specification

## E-Learning Course and Learning Management System (LMS)

| Document Attribute | Details |
| :--- | :--- |
| **Project Title** | E-Learning Course and Learning Management System (LMS) |
| **Document Type** | Phase 2 Database Design & MVP Architecture Document |
| **Version** | 1.0 |
| **Date** | December 23, 2026 |
| **Current Phase** | Phase 2: Data Collection and Database Design |
| **Document Status** | Draft — Awaiting Mentor / Owner Approval |
| **Database Engine** | MySQL 26.10.0 (`InnoDB`, `utf8mb4`) |
| **Database Name** | `elearning_lms` |
| **Application User** | `lms_user@localhost` (privileges scoped to `elearning_lms` only) |
| **Application Stack** | Python 3.11.9, Django 5.2.20, MySQL, SQL, Pandas, NumPy, OpenPyXL |
| **Reference Document** | PRD.md (local baseline document) (Phase 1 baseline — unmodified) |

> **Current Implementation Notice:** This document is a **design specification only**. No custom LMS tables have been created in MySQL yet, no Django models have been written, and no new migrations have been executed. Only Django's default built-in tables currently exist in `elearning_lms`.

---

## Table of Contents

1. [Database Overview](#1-database-overview)
2. [MVP Scope vs. Future Enhancements](#2-mvp-scope-vs-future-enhancements)
3. [MVP Database Scope Summary](#3-mvp-database-scope-summary)
4. [Entity Descriptions & Table Architecture Review (All 19 PRD Tables)](#4-entity-descriptions--table-architecture-review-all-19-prd-tables)
5. [Relationship Explanations](#5-relationship-explanations)
6. [Entity-Relationship (ER) Diagram](#6-entity-relationship-er-diagram)
7. [Normalization Analysis (1NF, 2NF, 3NF)](#7-normalization-analysis-1nf-2nf-3nf)
8. [Referential Integrity, Constraints & Indexing Strategy](#8-referential-integrity-constraints--indexing-strategy)
9. [Complete Data Dictionary (MVP & Post-MVP Tables)](#9-complete-data-dictionary-mvp--post-mvp-tables)
10. [Recommended Django Application Architecture](#10-recommended-django-application-architecture)
11. [Future Database Enhancements](#11-future-database-enhancements)
12. [Design Decisions Requiring Approval](#12-design-decisions-requiring-approval)

---

## 1. Database Overview

The E-Learning LMS uses a **relational MySQL database (`elearning_lms`)** managed alongside **Django 5.2.20** and queried directly with **SQL** where relational aggregations and reporting require extra clarity or speed.

### 1.1 Existing Database State (Verified Environment)

- **Server:** MySQL Server `26.10.0` running on `localhost:3306`
- **Dedicated User:** `lms_user@localhost` (has `ALL PRIVILEGES` **only** on `elearning_lms.*`)
- **Currently Existing Tables (10 default Django tables):**
  `auth_group`, `auth_group_permissions`, `auth_permission`, `auth_user`, `auth_user_groups`, `auth_user_user_permissions`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session`
- **Custom LMS Tables Created So Far:** **0** (all tables below are **Planned**)

### 1.2 Database Standards & Conventions

| Standard | Convention | Why It Matters (Beginner-Friendly) |
| :--- | :--- | :--- |
| **Storage Engine** | `InnoDB` | Supports transactions (all-or-nothing saves) and foreign keys so data never becomes orphaned. |
| **Character Set** | `utf8mb4` / `utf8mb4_unicode_ci` | Safely stores international names, symbols, math characters, and emojis. |
| **Naming Style** | Lowercase `snake_case`, plural table names | Consistent and easy to read in both SQL queries and Django (`db_table`). |
| **Primary Keys** | `BIGINT UNSIGNED AUTO_INCREMENT` (`id`) | Matches Django 5.2's default `BigAutoField`; avoids running out of IDs or composite-PK complexity. |
| **Money / Scores / Percentages** | `DECIMAL(p, s)` (never `FLOAT`) | Prevents rounding surprises like `59.9999999%` instead of `60.00%`. |
| **Timestamps** | `DATETIME(6)` stored in UTC | Matches Django's `USE_TZ = True` setting cleanly across time zones. |
| **Boolean Flags** | `TINYINT(1)` | MySQL's standard storage for Django `BooleanField` (`0` = False, `1` = True). |
| **Soft Deactivation** | `is_active = 0` / `status = 'ARCHIVED'` | Keeps historical grades and enrollments intact instead of deleting student records. |

### 1.3 Why Django's Built-In Tables Stay Alongside LMS Tables

Even after adding custom LMS tables, Django continues to use system tables such as `django_migrations` (tracks applied schema changes), `django_content_type` (tracks model metadata), `django_session` (tracks logged-in browser sessions), `auth_permission` / `auth_group` (permission framework), and `django_admin_log` (tracks changes made inside Django Admin). You do **not** need to replace those.

---

## 2. MVP Scope vs. Future Enhancements

Reviewing every functional requirement from PRD.md (local baseline document) (Section 7), the project is split into a realistic, beginner-friendly **MVP (Minimum Viable Product)** that delivers a complete, working LMS plus core internship data tools, and **Future Enhancements** that can be added cleanly after the MVP works end-to-end.

### 2.1 MVP — Essential Features (First Working LMS)

| Area | Included MVP Capabilities | PRD Reference |
| :--- | :--- | :--- |
| **Authentication & RBAC** | Student self-registration, login/logout, password change, profile editing, role-based redirects, server-side role protection (`Admin`, `Instructor`, `Student`), account deactivation. | `FR-AUTH-01` to `FR-AUTH-06` |
| **User Administration** | Admin CRUD, search/filter, role assignment, activate/deactivate users (basic admin tracking via Django Admin or manual checks). | `FR-USR-01`, `FR-USR-02` |
| **Course & Curriculum** | Category CRUD, Course CRUD (`Draft`/`Published`/`Archived`), ordered Modules and Lessons (text, external video link, validated downloadable file), catalog search/filter/pagination. | `FR-CRS-01` to `FR-CRS-05` |
| **Enrollment & Progress** | Student self-enrollment (duplicate-blocked), Admin manual enrollment, roster view, mark lesson complete/incomplete, automatic course completion percentage. | `FR-ENR-01`, `FR-ENR-03` to `FR-ENR-06` |
| **Quizzes & Assignments** | Quiz creation with MCQs and options, student quiz attempt with auto-grading and max-attempt limit, assignment creation, text/file submission with late flag, instructor grading with feedback, student gradebook view. | `FR-ASM-01` to `FR-ASM-07` |
| **Role Dashboards** | Clean summary dashboards for Admin, Instructor, and Student using real MySQL data. | `FR-DSH-01` to `FR-DSH-03` |
| **Core SQL, Pandas, NumPy & OpenPyXL** | Parameterized **SQL** summary queries, **Pandas** DataFrame shaping, **NumPy** descriptive stats (mean, median, std dev, percentiles, pass rate), and basic styled **OpenPyXL** `.xlsx` exports (Enrollment, Progress, Gradebook) **without requiring extra logging tables in MVP**. | `FR-ANL-01` to `FR-ANL-03`, `FR-XLS-04` |

### 2.2 Future Enhancements — Post-MVP (Build After MVP Is Working)

| Area | Deferred Features | Reason for Deferring |
| :--- | :--- | :--- |
| **Announcements & Notifications** | Global/course announcements, in-app notification bell, unread counts, email/SMS digests (`FR-NTF-01`–`03`). | Helpful UX, but not required for core learning, grading, or reporting flows. |
| **Import/Export History Logging** | Persistent `import_export_logs` table tracking every spreadsheet run (`FR-XLS-06`). | Core Excel exports/imports work without a separate log table; add right after MVP. |
| **Custom Audit Trail** | Dedicated immutable `audit_logs` table (`FR-AUD-01`). | Django Admin's built-in `django_admin_log` covers basic MVP admin actions. |
| **Advanced Bulk Excel Templates** | Multi-entity bulk imports with preview UI and row-level rollback (`FR-XLS-01`–`03`, `FR-XLS-05`). | Can be layered on top of verified MVP models once forms/validators exist. |
| **Advanced Analytics & Charts** | Date-range filters, at-risk learner alerts, histogram bins, interactive Chart.js visualizations (`FR-ANL-04`–`05`). | Builds directly on top of the MVP SQL + Pandas + NumPy service. |
| **Weighted Final Grade Engine** | Configurable weighted formulas combining quizzes & assignments (`FR-ASM-08`). | Basic percentages per item ship in MVP; weighting can follow once grading works. |
| **Course Approval Workflow & Unenroll** | Formal submit-for-approval queue (`FR-CRS-06`), student drop/unenroll history (`FR-ENR-02`), user summary pages (`FR-USR-03`). | Can be added with simple status transitions after core CRUD is stable. |
| **Long-Term PRD Roadmap** | PDF certificates/badges, discussion forums, DRF REST API/mobile app, payment gateway, live classes, AI recommendations, cloud deployment, SCORM/LTI/SSO. | Explicitly out of scope for the current internship release (PRD Section 16). |

---

## 3. MVP Database Scope Summary

All **19 tables** from `PRD.md` Section 11.3 were reviewed. Keeping the schema tight and focused gives **15 MVP tables** and **4 Post-MVP tables** (zero unnecessary tables invented):

| Scope Tier | Count | Tables |
| :--- | :---: | :--- |
| **MVP — Core LMS** | **15** | `users`, `user_profiles`, `categories`, `courses`, `modules`, `lessons`, `enrollments`, `lesson_progress`, `quizzes`, `questions`, `question_options`, `quiz_attempts`, `quiz_responses`, `assignments`, `submissions` |
| **Post-MVP (Deferred)** | **4** | `announcements`, `notifications`, `import_export_logs`, `audit_logs` |
| **Total Reviewed** | **19** | Matches PRD Section 11.3 completely |

> **Beginner Tip:** Starting with 15 well-designed tables gives you a **complete, realistic E-Learning platform** (accounts, courses, lessons, enrollments, progress, quizzes, assignments, grading) without getting buried in extra notification and logging boilerplate during your first build.

---

## 4. Entity Descriptions & Table Architecture Review (All 19 PRD Tables)

Every table below is currently **Planned** (not yet created in MySQL).

### 4.1 Accounts Domain (MVP)

#### 1. `users` — **MVP**
- **Purpose:** Stores login credentials, basic identity, active status, and role (`ADMIN`, `INSTRUCTOR`, `STUDENT`) for every LMS user. Implemented as a custom Django `AbstractUser` model (`db_table = 'users'`).
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** None (root entity)
- **Important Columns:** `username`, `email`, `password` (hashed), `first_name`, `last_name`, `role`, `is_active`, `is_staff`, `is_superuser`, `last_login`, `date_joined`
- **Relationships:**
  - `1:1` with `user_profiles`
  - `1:N` with `courses` (as instructor)
  - `1:N` with `enrollments` (as student)
  - `1:N` with `quiz_attempts` (as student)
  - `1:N` with `submissions` (as student, and optionally as `graded_by` instructor/admin)
  - *(Post-MVP)* `1:N` with `announcements`, `notifications`, `import_export_logs`, `audit_logs`
- **Review Note:** Keeping authentication fields lean here makes login fast. Unique constraints on `username` and `email` prevent duplicate accounts.

#### 2. `user_profiles` — **MVP**
- **Purpose:** Stores optional personal/profile metadata separated from authentication credentials.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** `user_id` → `users.id` (`UNIQUE`, `ON DELETE CASCADE`)
- **Important Columns:** `user_id`, `bio`, `phone`, `avatar_path`, `department_or_title`, `updated_at`
- **Relationships:** `1:1` with `users`
- **Review Note:** Separates rarely changed profile fields from frequently queried auth data. No redundant user columns (such as `email` or `role`) are duplicated here.

### 4.2 Courses Domain (MVP)

#### 3. `categories` — **MVP**
- **Purpose:** Classifies courses into subject areas (e.g., Python, Data Science, Web Development, Databases).
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** None (lookup entity)
- **Important Columns:** `name`, `slug`, `description`, `is_active`, `created_at`, `updated_at`
- **Relationships:** `1:N` with `courses`
- **Review Note:** Pulling category names out of `courses` satisfies **3NF** (renaming a category updates exactly one row).

#### 4. `courses` — **MVP**
- **Purpose:** Master catalog record for each course, including owner, category, difficulty level, and publishing status.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `category_id` → `categories.id` (`ON DELETE RESTRICT`)
  - `instructor_id` → `users.id` (`ON DELETE RESTRICT`)
- **Important Columns:** `category_id`, `instructor_id`, `course_code`, `title`, `slug`, `description`, `level`, `status` (`DRAFT`/`PUBLISHED`/`ARCHIVED`), `duration_hours`, `thumbnail_path`, `created_at`, `updated_at`
- **Relationships:**
  - `N:1` with `categories`
  - `N:1` with `users` (instructor)
  - `1:N` with `modules`, `enrollments`, `quizzes`, `assignments`
  - *(Post-MVP)* `1:N` with `announcements`
- **Review Note:** `ON DELETE RESTRICT` prevents accidentally deleting a category or instructor while courses still depend on them.

#### 5. `modules` — **MVP**
- **Purpose:** Ordered chapters/sections that organize lessons inside a course.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** `course_id` → `courses.id` (`ON DELETE CASCADE`)
- **Important Columns:** `course_id`, `title`, `description`, `order_index`, `is_published`, `created_at`, `updated_at`
- **Relationships:**
  - `N:1` with `courses`
  - `1:N` with `lessons`, `quizzes` (optional), `assignments` (optional)
- **Review Note:** `UNIQUE(course_id, order_index)` guarantees no two modules inside the same course share the same sequence number.

#### 6. `lessons` — **MVP**
- **Purpose:** Individual learning units within a module (reading text, external video link, or downloadable file).
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** `module_id` → `modules.id` (`ON DELETE CASCADE`)
- **Important Columns:** `module_id`, `title`, `lesson_type` (`TEXT`/`VIDEO_LINK`/`DOCUMENT`), `content`, `video_url`, `attachment_path`, `duration_minutes`, `order_index`, `is_published`, `created_at`, `updated_at`
- **Relationships:**
  - `N:1` with `modules`
  - `1:N` with `lesson_progress`
- **Review Note:** `UNIQUE(module_id, order_index)` keeps lesson order deterministic. Validate that `video_url` is set when type is `VIDEO_LINK`, `attachment_path` when `DOCUMENT`, and `content` when `TEXT`.

### 4.3 Enrollments Domain (MVP)

#### 7. `enrollments` — **MVP**
- **Purpose:** Junction table linking a student to a course and tracking enrollment lifecycle and overall progress.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `student_id` → `users.id` (`ON DELETE RESTRICT`)
  - `course_id` → `courses.id` (`ON DELETE RESTRICT`)
- **Important Columns:** `student_id`, `course_id`, `status` (`ACTIVE`/`COMPLETED`/`DROPPED`), `progress_percent`, `enrolled_at`, `completed_at`, `updated_at`
- **Relationships:**
  - Resolves `M:N` between `users (students)` and `courses`
  - `1:N` with `lesson_progress`
- **Review Note:** `UNIQUE(student_id, course_id)` prevents duplicate enrollments. `progress_percent` is a **controlled cached column** (see Section 7.3).

#### 8. `lesson_progress` — **MVP**
- **Purpose:** Junction table tracking whether a specific enrolled student has completed a specific lesson.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `enrollment_id` → `enrollments.id` (`ON DELETE CASCADE`)
  - `lesson_id` → `lessons.id` (`ON DELETE CASCADE`)
- **Important Columns:** `enrollment_id`, `lesson_id`, `is_completed`, `completed_at`, `last_accessed_at`
- **Relationships:** Resolves `M:N` between `enrollments` and `lessons`
- **Review Note:** `UNIQUE(enrollment_id, lesson_id)` ensures one row per student-lesson pair. Service logic must verify that `lesson.module.course_id == enrollment.course_id`.

### 4.4 Assessments Domain (MVP)

#### 9. `quizzes` — **MVP**
- **Purpose:** Defines a graded quiz attached to a course (and optionally to a specific module).
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `course_id` → `courses.id` (`ON DELETE CASCADE`)
  - `module_id` → `modules.id` (`NULL`, `ON DELETE SET NULL`)
- **Important Columns:** `course_id`, `module_id`, `title`, `instructions`, `pass_percent`, `max_attempts`, `time_limit_minutes`, `weight_percent`, `is_published`, `available_from`, `available_until`, `created_at`, `updated_at`
- **Relationships:**
  - `N:1` with `courses` (and optional `N:1` with `modules`)
  - `1:N` with `questions`, `quiz_attempts`
- **Review Note:** Keep `weight_percent` nullable/default `0.00` in MVP so weighting works seamlessly later without altering the table. Validate that if `module_id` is set, `module.course_id == course_id`.

#### 10. `questions` — **MVP**
- **Purpose:** Stores individual multiple-choice questions belonging to a quiz.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** `quiz_id` → `quizzes.id` (`ON DELETE CASCADE`)
- **Important Columns:** `quiz_id`, `question_text`, `points`, `order_index`, `created_at`, `updated_at`
- **Relationships:**
  - `N:1` with `quizzes`
  - `1:N` with `question_options`, `quiz_responses`
- **Review Note:** `CHECK (points > 0)` ensures valid scoring. `UNIQUE(quiz_id, order_index)` avoids duplicate ordering inside a quiz.

#### 11. `question_options` — **MVP**
- **Purpose:** Stores selectable answer choices for each MCQ question and identifies which choice is correct.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:** `question_id` → `questions.id` (`ON DELETE CASCADE`)
- **Important Columns:** `question_id`, `option_text`, `is_correct`, `order_index`
- **Relationships:**
  - `N:1` with `questions`
  - `1:N` with `quiz_responses` (when selected by a student)
- **Review Note:** Validated in Django form/service layer so every active question has at least one option marked `is_correct = 1` (single-choice MCQ recommended for MVP).

#### 12. `quiz_attempts` — **MVP**
- **Purpose:** Records each student submission/attempt for a quiz along with point-in-time score snapshots.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `quiz_id` → `quizzes.id` (`ON DELETE RESTRICT`)
  - `student_id` → `users.id` (`ON DELETE RESTRICT`)
- **Important Columns:** `quiz_id`, `student_id`, `attempt_number`, `score_obtained`, `max_score`, `percentage`, `passed`, `started_at`, `submitted_at`
- **Relationships:**
  - `N:1` with `quizzes` and `users (student)`
  - `1:N` with `quiz_responses`
- **Review Note:** `UNIQUE(quiz_id, student_id, attempt_number)` prevents duplicate attempt numbering. `max_score`, `percentage`, and `passed` are **historical snapshots** so future quiz edits do not rewrite past student results.

#### 13. `quiz_responses` — **MVP**
- **Purpose:** Stores which option a student selected for each question during a quiz attempt.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `attempt_id` → `quiz_attempts.id` (`ON DELETE CASCADE`)
  - `question_id` → `questions.id` (`ON DELETE RESTRICT`)
  - `selected_option_id` → `question_options.id` (`NULL`, `ON DELETE RESTRICT`)
- **Important Columns:** `attempt_id`, `question_id`, `selected_option_id`, `is_correct`, `points_awarded`
- **Relationships:** Resolves `M:N` between `quiz_attempts` and `questions`
- **Review Note:** `selected_option_id` is nullable so unanswered/skipped questions can still be recorded cleanly. Service logic must verify `selected_option.question_id == question_id`.

#### 14. `assignments` — **MVP**
- **Purpose:** Defines coursework tasks requiring student text/file submission and manual instructor grading.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `course_id` → `courses.id` (`ON DELETE CASCADE`)
  - `module_id` → `modules.id` (`NULL`, `ON DELETE SET NULL`)
- **Important Columns:** `course_id`, `module_id`, `title`, `instructions`, `max_marks`, `weight_percent`, `due_date`, `is_published`, `created_at`, `updated_at`
- **Relationships:**
  - `N:1` with `courses` (and optional `N:1` with `modules`)
  - `1:N` with `submissions`
- **Review Note:** `CHECK (max_marks > 0)`. If `module_id` is set, validate `module.course_id == course_id`.

#### 15. `submissions` — **MVP**
- **Purpose:** Stores each student's assignment work, late status, marks, feedback, and grading attribution.
- **Primary Key:** `id` (`BIGINT UNSIGNED`)
- **Foreign Keys:**
  - `assignment_id` → `assignments.id` (`ON DELETE RESTRICT`)
  - `student_id` → `users.id` (`ON DELETE RESTRICT`)
  - `graded_by_id` → `users.id` (`NULL`, `ON DELETE SET NULL`)
- **Important Columns:** `assignment_id`, `student_id`, `submission_text`, `file_path`, `submitted_at`, `is_late`, `status` (`SUBMITTED`/`GRADED`/`RESUBMIT_REQ`), `marks_obtained`, `feedback`, `graded_by_id`, `graded_at`, `updated_at`
- **Relationships:** Resolves `M:N` between `users (students)` and `assignments` (plus optional `N:1` grader link to `users`)
- **Review Note:** `UNIQUE(assignment_id, student_id)` fits a single latest-submission workflow for MVP. Validate `0 <= marks_obtained <= assignment.max_marks` in Django forms/services.

### 4.5 Post-MVP Tables (Reviewed & Deferred)

| # | Table Name | Purpose | Primary Key | Foreign Keys | Important Columns | Relationships | Status |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **16** | `announcements` | Platform-wide or course-specific notices posted by Admins or Instructors. | `id` | `course_id` → `courses.id` (`NULL` = global, `ON DELETE CASCADE`); `author_id` → `users.id` (`ON DELETE RESTRICT`) | `title`, `body`, `created_at`, `updated_at` | `N:1` optional with `courses`; `N:1` with `users` | **Post-MVP** |
| **17** | `notifications` | In-app event alerts per user (enrollment, grades, announcements, reminders). | `id` | `recipient_id` → `users.id` (`ON DELETE CASCADE`) | `title`, `message`, `notification_type`, `related_url`, `is_read`, `created_at` | `N:1` with `users` | **Post-MVP** |
| **18** | `import_export_logs` | Tracks bulk Excel import/export runs, row counts, and row-level error summaries. | `id` | `performed_by_id` → `users.id` (`ON DELETE SET NULL`) | `operation_type`, `entity_type`, `file_name`, `total_rows`, `success_rows`, `failed_rows`, `status`, `error_summary`, `created_at` | `N:1` with `users` | **Post-MVP** |
| **19** | `audit_logs` | Append-only security/admin trail (role changes, deactivations, course archival). | `id` | `actor_id` → `users.id` (`NULL`, `ON DELETE SET NULL`) | `action`, `target_type`, `target_id`, `description`, `ip_address`, `created_at` | `N:1` optional with `users` | **Post-MVP** |

> **Architecture Verdict:** All 19 tables serve a distinct purpose with **no redundant duplicate tables**. Deferring tables 16–19 keeps the MVP clean, focused, and achievable during a beginner internship while preserving a clear migration path later.

---

## 5. Relationship Explanations

### 5.1 One-to-One (`1:1`)
- **`users` ↔ `user_profiles`:** Every user has at most one profile record (`user_profiles.user_id` is both a Foreign Key and `UNIQUE`).

### 5.2 One-to-Many (`1:N`)
- **`categories` → `courses`:** One category contains many courses; each course belongs to one category.
- **`users` (Instructor) → `courses`:** One instructor can teach many courses; each course has one primary instructor.
- **`courses` → `modules` → `lessons`:** Hierarchical curriculum structure (`1` course → many modules → many lessons).
- **`courses` → `quizzes` / `assignments`:** One course can have multiple quizzes and assignments.
- **`modules` → `quizzes` / `assignments` (optional):** A quiz or assignment can optionally be linked to a specific module.
- **`quizzes` → `questions` → `question_options`:** One quiz has many questions; each question has many MCQ options.
- **`users` (Student) → `quiz_attempts`:** One student may take multiple attempts at a quiz (up to `max_attempts`).
- **`users` (Grader) → `submissions` (optional):** One instructor/admin can grade many student submissions.

### 5.3 Many-to-Many (`M:N` Resolved via Junction Tables)
Relational databases cannot store `M:N` links directly inside one column, so **four junction tables** resolve them cleanly and also store relationship-specific data:

| Left Entity | Right Entity | Junction Table | Why a Junction Table Is Needed |
| :--- | :--- | :--- | :--- |
| `users` (Students) | `courses` | **`enrollments`** | One student enrolls in many courses; one course has many students. Also stores `status`, `enrolled_at`, and `progress_percent`. |
| `enrollments` | `lessons` | **`lesson_progress`** | One enrollment spans many lessons; one lesson is tracked across many enrollments. Also stores `is_completed` and `completed_at`. |
| `quiz_attempts` | `questions` | **`quiz_responses`** | One attempt answers many questions; one question is answered in many attempts. Also stores `selected_option_id`, `is_correct`, and `points_awarded`. |
| `users` (Students) | `assignments` | **`submissions`** | One student submits many assignments; one assignment receives many submissions. Also stores `file_path`, `is_late`, `marks_obtained`, and `feedback`. |

---

## 6. Entity-Relationship (ER) Diagram

### 6.1 MVP ER Diagram (15 Core Tables)

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : "has profile"
    USERS ||--o{ COURSES : "instructs"
    USERS ||--o{ ENROLLMENTS : "enrolls in"
    USERS ||--o{ QUIZ_ATTEMPTS : "attempts"
    USERS ||--o{ SUBMISSIONS : "submits"
    USERS o|--o{ SUBMISSIONS : "grades"

    CATEGORIES ||--o{ COURSES : "classifies"
    COURSES ||--o{ MODULES : "contains"
    MODULES ||--o{ LESSONS : "includes"

    COURSES ||--o{ ENROLLMENTS : "tracks"
    ENROLLMENTS ||--o{ LESSON_PROGRESS : "records"
    LESSONS ||--o{ LESSON_PROGRESS : "completed via"

    COURSES ||--o{ QUIZZES : "has"
    MODULES o|--o{ QUIZZES : "groups optional"
    QUIZZES ||--o{ QUESTIONS : "contains"
    QUESTIONS ||--o{ QUESTION_OPTIONS : "offers"
    QUIZZES ||--o{ QUIZ_ATTEMPTS : "receives"
    QUIZ_ATTEMPTS ||--o{ QUIZ_RESPONSES : "captures"
    QUESTIONS ||--o{ QUIZ_RESPONSES : "answered in"
    QUESTION_OPTIONS o|--o{ QUIZ_RESPONSES : "selected in"

    COURSES ||--o{ ASSIGNMENTS : "includes"
    MODULES o|--o{ ASSIGNMENTS : "groups optional"
    ASSIGNMENTS ||--o{ SUBMISSIONS : "collects"
```

### 6.2 Post-MVP Extension Entities (4 Deferred Tables)

```mermaid
erDiagram
    USERS ||--o{ ANNOUNCEMENTS : "authors"
    COURSES o|--o{ ANNOUNCEMENTS : "scopes optional"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS o|--o{ IMPORT_EXPORT_LOGS : "runs"
    USERS o|--o{ AUDIT_LOGS : "performs"
```

---

## 7. Normalization Analysis (1NF, 2NF, 3NF)

### 7.1 First Normal Form (1NF) — Atomic Values & No Repeating Groups
- Every column stores **one single value** (atomic): no comma-separated lists of enrolled courses, tags, or MCQ options inside one field.
- Repeating groups are moved into child tables (`modules`, `lessons`, `questions`, `question_options`, `quiz_responses`).
- Every table has a single, unambiguous primary key (`id`).

### 7.2 Second Normal Form (2NF) — No Partial Dependencies
- Because every table uses a single-column surrogate primary key (`id`), non-key columns depend on the **entire** primary key — partial dependencies are impossible.
- Natural composite keys (such as `(student_id, course_id)` in `enrollments` or `(enrollment_id, lesson_id)` in `lesson_progress`) are enforced via `UNIQUE` constraints; all attributes in those tables (`status`, `enrolled_at`, `is_completed`, `completed_at`) depend on the **full pair**, not just one half.

### 7.3 Third Normal Form (3NF) — No Transitive Dependencies & Intentional Snapshots
- Reference data is factored out into its own tables:
  - Category names live **only** in `categories`, not copied into `courses`.
  - Instructor names/emails live **only** in `users`, not copied into `courses`.
  - Course titles live **only** in `courses`, not copied into `enrollments`, `quizzes`, or `assignments`.
  - Student details live **only** in `users`, not copied into `submissions` or `quiz_attempts`.

#### Intentional Denormalization / Historical Snapshot Review

In real-world LMS databases, strict textbook 3NF sometimes conflicts with **historical accuracy** or **query speed**. Below are the **only four** derived/cached columns in the design and why each exists:

| Table.Column | Derived From | Classification | Recommendation |
| :--- | :--- | :--- | :--- |
| `enrollments.progress_percent` | `completed_lessons / total_published_lessons × 100` | Cached value (performance) | **Keep cached** and recalculate strictly through one helper function (`recalculate_progress()`), *or* compute dynamically in SQL/ORM for MVP if preferred (see Section 12). |
| `quiz_attempts.max_score`, `percentage`, `passed` | `questions.points`, `score_obtained`, `quizzes.pass_percent` | Historical snapshot | **Keep stored.** If an instructor edits a quiz later, past student grades must remain historically accurate. |
| `quiz_responses.is_correct`, `points_awarded` | `question_options.is_correct`, `questions.points` | Historical snapshot | **Keep stored.** Protects past attempt grading from later edits to answer keys or point values. |
| `submissions.is_late` | `submitted_at > assignments.due_date` | Historical snapshot | **Keep stored** (set at submission time) so future due-date extensions do not retroactively alter lateness flags. |

---

## 8. Referential Integrity, Constraints & Indexing Strategy

### 8.1 Foreign Key `ON DELETE` Policy Summary

- **`RESTRICT` / `PROTECT` (Preserve Academic History):** Used on `categories → courses`, `users → courses`, `users → enrollments`, `courses → enrollments`, `quizzes → quiz_attempts`, `users → quiz_attempts`, `questions → quiz_responses`, `question_options → quiz_responses`, `assignments → submissions`, `users → submissions`.
- **`CASCADE` (Owned Child Records):** Used on `users → user_profiles`, `courses → modules`, `modules → lessons`, `enrollments → lesson_progress`, `lessons → lesson_progress`, `courses → quizzes`, `quizzes → questions`, `questions → question_options`, `quiz_attempts → quiz_responses`, `courses → assignments`.
- **`SET NULL` (Optional Attribution/Context):** Used on `modules → quizzes.module_id`, `modules → assignments.module_id`, `users → submissions.graded_by_id`, and Post-MVP log actor fields.

### 8.2 Key Unique & Check Constraints

| Table | Constraint Type | Definition | Purpose |
| :--- | :--- | :--- | :--- |
| `users` | `UNIQUE` | `(username)`, `(email)` | Prevent duplicate login identities |
| `user_profiles` | `UNIQUE` | `(user_id)` | Enforce `1:1` relation with `users` |
| `categories` | `UNIQUE` | `(name)`, `(slug)` | Avoid duplicate categories and URL conflicts |
| `courses` | `UNIQUE` | `(course_code)`, `(slug)` | Unique catalog code and clean URL slug |
| `modules` | `UNIQUE` | `(course_id, order_index)` | Deterministic module ordering |
| `lessons` | `UNIQUE` | `(module_id, order_index)` | Deterministic lesson ordering |
| `enrollments` | `UNIQUE` | `(student_id, course_id)` | Block duplicate student enrollments |
| `lesson_progress` | `UNIQUE` | `(enrollment_id, lesson_id)` | One completion record per lesson per enrollment |
| `questions` | `UNIQUE` | `(quiz_id, order_index)` | Deterministic question ordering |
| `quiz_attempts` | `UNIQUE` | `(quiz_id, student_id, attempt_number)` | Unique sequential attempt numbers |
| `quiz_responses` | `UNIQUE` | `(attempt_id, question_id)` | One recorded response per question per attempt |
| `submissions` | `UNIQUE` | `(assignment_id, student_id)` | One active submission record per student per assignment |
| `quizzes` | `CHECK` | `pass_percent >= 0 AND pass_percent <= 100` | Valid passing threshold |
| `quizzes` | `CHECK` | `max_attempts >= 1` | At least one attempt allowed |
| `questions` | `CHECK` | `points > 0` | Positive question points |
| `assignments` | `CHECK` | `max_marks > 0` | Positive assignment marks |

*(Note: Application-level Django `clean()` / service checks will also validate cross-table rules that MySQL foreign keys alone cannot express: e.g., `lesson.module.course_id == enrollment.course_id`, `selected_option.question_id == question_id`, `marks_obtained <= assignment.max_marks`, and role matching for `instructor_id` / `student_id`.)*

### 8.3 Planned Indexes (Speeding Up Lookups & SQL Reports)

In addition to automatic primary-key, foreign-key, and unique indexes, create explicit B-tree indexes on:

- `users`: `(role, is_active)` — fast role counts & Admin user filtering
- `courses`: `(status, category_id)`, `(instructor_id, status)` — fast catalog & Instructor dashboards
- `enrollments`: `(course_id, status)`, `(student_id, status)`, `(enrolled_at)` — fast rosters & monthly trend SQL queries
- `lesson_progress`: `(enrollment_id, is_completed)` — fast completion percentage math
- `quiz_attempts`: `(student_id, quiz_id)`, `(submitted_at)` — fast attempt checks & analytics extracts
- `submissions`: `(assignment_id, status)`, `(submitted_at)` — fast Instructor pending-grading queue

---

## 9. Complete Data Dictionary (MVP & Post-MVP Tables)

*Column notation: **PK** = Primary Key, **FK** = Foreign Key, **UQ** = Unique, **NN** = Not Null, **IX** = Indexed.*

### 9.1 `users` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Surrogate user identifier |
| `username` | `VARCHAR(150)` | No | — | UQ, NN | Unique login username |
| `email` | `VARCHAR(254)` | No | — | UQ, NN | Unique email address |
| `password` | `VARCHAR(128)` | No | — | NN | Django-hashed password (never plaintext) |
| `first_name` | `VARCHAR(150)` | No | `''` | NN | Given name |
| `last_name` | `VARCHAR(150)` | No | `''` | NN | Family name |
| `role` | `VARCHAR(20)` | No | `'STUDENT'` | NN, IX | `ADMIN`, `INSTRUCTOR`, or `STUDENT` |
| `is_active` | `TINYINT(1)` | No | `1` | NN, IX | Soft-deactivation flag (`0` blocks login) |
| `is_staff` | `TINYINT(1)` | No | `0` | NN | Access to Django Admin interface |
| `is_superuser` | `TINYINT(1)` | No | `0` | NN | Full Django superuser flag |
| `last_login` | `DATETIME(6)` | Yes | `NULL` | — | Last successful login (UTC) |
| `date_joined` | `DATETIME(6)` | No | `CURRENT_TIMESTAMP(6)` | NN | Account creation timestamp (UTC) |

### 9.2 `user_profiles` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Profile identifier |
| `user_id` | `BIGINT UNSIGNED` | No | — | FK (`users.id`), UQ | Linked user (`1:1`, `CASCADE`) |
| `bio` | `TEXT` | No | `''` | NN | Short biography |
| `phone` | `VARCHAR(25)` | No | `''` | NN | Optional contact number |
| `avatar_path` | `VARCHAR(255)` | Yes | `NULL` | — | Relative path under `MEDIA_ROOT` |
| `department_or_title` | `VARCHAR(120)` | No | `''` | NN | Student program or instructor title |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last profile update timestamp |

### 9.3 `categories` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Category identifier |
| `name` | `VARCHAR(100)` | No | — | UQ, NN | Display name (e.g., `Data Science`) |
| `slug` | `VARCHAR(120)` | No | — | UQ, NN | URL-safe identifier |
| `description` | `TEXT` | No | `''` | NN | Optional category summary |
| `is_active` | `TINYINT(1)` | No | `1` | NN | Whether selectable in catalog |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.4 `courses` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Course identifier |
| `category_id` | `BIGINT UNSIGNED` | No | — | FK (`categories.id`), IX | Course category (`RESTRICT`) |
| `instructor_id` | `BIGINT UNSIGNED` | No | — | FK (`users.id`), IX | Course owner/instructor (`RESTRICT`) |
| `course_code` | `VARCHAR(30)` | No | — | UQ, NN | Short code (e.g., `PY-101`) |
| `title` | `VARCHAR(200)` | No | — | NN | Full course title |
| `slug` | `VARCHAR(220)` | No | — | UQ, NN | URL-safe slug |
| `description` | `TEXT` | No | — | NN | Course overview and outcomes |
| `level` | `VARCHAR(20)` | No | `'BEGINNER'` | NN | `BEGINNER`, `INTERMEDIATE`, `ADVANCED` |
| `status` | `VARCHAR(20)` | No | `'DRAFT'` | NN, IX | `DRAFT`, `PUBLISHED`, `ARCHIVED` |
| `duration_hours` | `DECIMAL(5,2)` | No | `0.00` | NN | Estimated learning duration |
| `thumbnail_path` | `VARCHAR(255)` | Yes | `NULL` | — | Optional thumbnail path under `MEDIA_ROOT` |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.5 `modules` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Module identifier |
| `course_id` | `BIGINT UNSIGNED` | No | — | FK (`courses.id`), UQ w/ order | Parent course (`CASCADE`) |
| `title` | `VARCHAR(200)` | No | — | NN | Module title |
| `description` | `TEXT` | No | `''` | NN | Optional module overview |
| `order_index` | `INT UNSIGNED` | No | `1` | NN, UQ w/ course | Display sequence inside course |
| `is_published` | `TINYINT(1)` | No | `1` | NN | Visibility to enrolled students |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.6 `lessons` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Lesson identifier |
| `module_id` | `BIGINT UNSIGNED` | No | — | FK (`modules.id`), UQ w/ order | Parent module (`CASCADE`) |
| `title` | `VARCHAR(200)` | No | — | NN | Lesson title |
| `lesson_type` | `VARCHAR(20)` | No | `'TEXT'` | NN | `TEXT`, `VIDEO_LINK`, or `DOCUMENT` |
| `content` | `LONGTEXT` | No | `''` | NN | Lesson body text or notes |
| `video_url` | `VARCHAR(500)` | Yes | `NULL` | — | Optional external video link |
| `attachment_path` | `VARCHAR(255)` | Yes | `NULL` | — | Optional validated file (PDF/PPTX/DOCX/TXT) |
| `duration_minutes` | `INT UNSIGNED` | No | `0` | NN | Estimated lesson duration |
| `order_index` | `INT UNSIGNED` | No | `1` | NN, UQ w/ module | Display sequence inside module |
| `is_published` | `TINYINT(1)` | No | `1` | NN | Visibility & denominator for progress % |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.7 `enrollments` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Enrollment identifier |
| `student_id` | `BIGINT UNSIGNED` | No | — | FK (`users.id`), UQ w/ course | Enrolled student (`RESTRICT`) |
| `course_id` | `BIGINT UNSIGNED` | No | — | FK (`courses.id`), UQ w/ student | Target course (`RESTRICT`) |
| `status` | `VARCHAR(20)` | No | `'ACTIVE'` | NN, IX | `ACTIVE`, `COMPLETED`, `DROPPED` |
| `progress_percent` | `DECIMAL(5,2)` | No | `0.00` | NN | Cached completion % (`0.00`–`100.00`) |
| `enrolled_at` | `DATETIME(6)` | No | Auto | NN, IX | Enrollment timestamp |
| `completed_at` | `DATETIME(6)` | Yes | `NULL` | — | Timestamp when completion reached 100% |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.8 `lesson_progress` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Progress record identifier |
| `enrollment_id` | `BIGINT UNSIGNED` | No | — | FK (`enrollments.id`), UQ w/ lesson | Parent enrollment (`CASCADE`) |
| `lesson_id` | `BIGINT UNSIGNED` | No | — | FK (`lessons.id`), UQ w/ enrollment | Tracked lesson (`CASCADE`) |
| `is_completed` | `TINYINT(1)` | No | `0` | NN, IX | Completion toggle |
| `completed_at` | `DATETIME(6)` | Yes | `NULL` | — | When marked complete |
| `last_accessed_at` | `DATETIME(6)` | No | Auto | NN | Last time student opened the lesson |

### 9.9 `quizzes` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Quiz identifier |
| `course_id` | `BIGINT UNSIGNED` | No | — | FK (`courses.id`) | Parent course (`CASCADE`) |
| `module_id` | `BIGINT UNSIGNED` | Yes | `NULL` | FK (`modules.id`) | Optional module link (`SET NULL`) |
| `title` | `VARCHAR(200)` | No | — | NN | Quiz title |
| `instructions` | `TEXT` | No | `''` | NN | Guidelines displayed before starting |
| `pass_percent` | `DECIMAL(5,2)` | No | `50.00` | NN, CHECK `0..100` | Minimum percentage required to pass |
| `max_attempts` | `INT UNSIGNED` | No | `1` | NN, CHECK `>= 1` | Maximum allowed attempts per student |
| `time_limit_minutes` | `INT UNSIGNED` | Yes | `NULL` | — | Optional time limit |
| `weight_percent` | `DECIMAL(5,2)` | No | `0.00` | NN | Optional weight for future weighted grades |
| `is_published` | `TINYINT(1)` | No | `0` | NN | Visible to enrolled students when `1` |
| `available_from` | `DATETIME(6)` | Yes | `NULL` | — | Optional opening date |
| `available_until` | `DATETIME(6)` | Yes | `NULL` | — | Optional closing date |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.10 `questions` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Question identifier |
| `quiz_id` | `BIGINT UNSIGNED` | No | — | FK (`quizzes.id`), UQ w/ order | Parent quiz (`CASCADE`) |
| `question_text` | `TEXT` | No | — | NN | Question prompt |
| `points` | `DECIMAL(6,2)` | No | `1.00` | NN, CHECK `> 0` | Point value of question |
| `order_index` | `INT UNSIGNED` | No | `1` | NN, UQ w/ quiz | Display order inside quiz |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.11 `question_options` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Option identifier |
| `question_id` | `BIGINT UNSIGNED` | No | — | FK (`questions.id`) | Parent question (`CASCADE`) |
| `option_text` | `VARCHAR(500)` | No | — | NN | Answer choice text |
| `is_correct` | `TINYINT(1)` | No | `0` | NN | Correct-answer indicator |
| `order_index` | `INT UNSIGNED` | No | `1` | NN | Choice display order |

### 9.12 `quiz_attempts` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Attempt identifier |
| `quiz_id` | `BIGINT UNSIGNED` | No | — | FK (`quizzes.id`), UQ | Target quiz (`RESTRICT`) |
| `student_id` | `BIGINT UNSIGNED` | No | — | FK (`users.id`), UQ, IX | Student taking quiz (`RESTRICT`) |
| `attempt_number` | `INT UNSIGNED` | No | `1` | NN, UQ w/ quiz+student | Sequential attempt counter |
| `score_obtained` | `DECIMAL(7,2)` | No | `0.00` | NN | Total points earned |
| `max_score` | `DECIMAL(7,2)` | No | `0.00` | NN | Snapshot of total quiz points at submission |
| `percentage` | `DECIMAL(5,2)` | No | `0.00` | NN | Snapshot percentage score |
| `passed` | `TINYINT(1)` | No | `0` | NN | Snapshot pass/fail outcome |
| `started_at` | `DATETIME(6)` | No | Auto | NN | When attempt started |
| `submitted_at` | `DATETIME(6)` | Yes | `NULL` | IX | When attempt was submitted |

### 9.13 `quiz_responses` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Response identifier |
| `attempt_id` | `BIGINT UNSIGNED` | No | — | FK (`quiz_attempts.id`), UQ w/ question | Parent attempt (`CASCADE`) |
| `question_id` | `BIGINT UNSIGNED` | No | — | FK (`questions.id`), UQ w/ attempt | Answered question (`RESTRICT`) |
| `selected_option_id` | `BIGINT UNSIGNED` | Yes | `NULL` | FK (`question_options.id`) | Chosen option (`RESTRICT`; `NULL` if skipped) |
| `is_correct` | `TINYINT(1)` | No | `0` | NN | Snapshot correctness flag |
| `points_awarded` | `DECIMAL(6,2)` | No | `0.00` | NN | Snapshot points awarded |

### 9.14 `assignments` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Assignment identifier |
| `course_id` | `BIGINT UNSIGNED` | No | — | FK (`courses.id`) | Parent course (`CASCADE`) |
| `module_id` | `BIGINT UNSIGNED` | Yes | `NULL` | FK (`modules.id`) | Optional module link (`SET NULL`) |
| `title` | `VARCHAR(200)` | No | — | NN | Assignment title |
| `instructions` | `TEXT` | No | — | NN | Prompt and grading criteria |
| `max_marks` | `DECIMAL(6,2)` | No | `100.00` | NN, CHECK `> 0` | Maximum achievable score |
| `weight_percent` | `DECIMAL(5,2)` | No | `0.00` | NN | Optional weight for future weighted grades |
| `due_date` | `DATETIME(6)` | Yes | `NULL` | IX | Submission deadline (UTC) |
| `is_published` | `TINYINT(1)` | No | `0` | NN | Visible to enrolled students when `1` |
| `created_at` | `DATETIME(6)` | No | Auto | NN | Creation timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.15 `submissions` (MVP)

| Column | MySQL Data Type | Null? | Default | Key / Constraint | Description |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `id` | `BIGINT UNSIGNED` | No | `AUTO_INCREMENT` | PK | Submission identifier |
| `assignment_id` | `BIGINT UNSIGNED` | No | — | FK (`assignments.id`), UQ w/ student, IX | Target assignment (`RESTRICT`) |
| `student_id` | `BIGINT UNSIGNED` | No | — | FK (`users.id`), UQ w/ assignment | Submitting student (`RESTRICT`) |
| `submission_text` | `LONGTEXT` | No | `''` | NN | Optional text answer |
| `file_path` | `VARCHAR(255)` | Yes | `NULL` | — | Optional uploaded file under `MEDIA_ROOT` |
| `submitted_at` | `DATETIME(6)` | No | Auto | NN, IX | Submission timestamp |
| `is_late` | `TINYINT(1)` | No | `0` | NN | Snapshot flag if submitted after `due_date` |
| `status` | `VARCHAR(20)` | No | `'SUBMITTED'` | NN, IX | `SUBMITTED`, `GRADED`, `RESUBMIT_REQ` |
| `marks_obtained` | `DECIMAL(6,2)` | Yes | `NULL` | — | Instructor-assigned marks (`0..max_marks`) |
| `feedback` | `TEXT` | No | `''` | NN | Qualitative instructor comments |
| `graded_by_id` | `BIGINT UNSIGNED` | Yes | `NULL` | FK (`users.id`) | Grader (`SET NULL`) |
| `graded_at` | `DATETIME(6)` | Yes | `NULL` | — | Grading timestamp |
| `updated_at` | `DATETIME(6)` | No | Auto | NN | Last update timestamp |

### 9.16 Post-MVP Tables (Deferred Data Dictionary Summary)

| Table | Key Columns & Data Types | Notes |
| :--- | :--- | :--- |
| `announcements` | `id BIGINT PK`, `course_id BIGINT NULL FK`, `author_id BIGINT FK`, `title VARCHAR(200)`, `body TEXT`, `created_at DATETIME(6)` | `course_id IS NULL` represents a global announcement |
| `notifications` | `id BIGINT PK`, `recipient_id BIGINT FK`, `title VARCHAR(200)`, `message TEXT`, `notification_type VARCHAR(40)`, `related_url VARCHAR(255)`, `is_read TINYINT(1)`, `created_at DATETIME(6)` | Index `(recipient_id, is_read)` for unread bell badge |
| `import_export_logs` | `id BIGINT PK`, `performed_by_id BIGINT NULL FK`, `operation_type VARCHAR(10)`, `entity_type VARCHAR(50)`, `file_name VARCHAR(255)`, `total_rows INT`, `success_rows INT`, `failed_rows INT`, `status VARCHAR(20)`, `error_summary TEXT`, `created_at DATETIME(6)` | Supports Excel operation auditing |
| `audit_logs` | `id BIGINT PK`, `actor_id BIGINT NULL FK`, `action VARCHAR(80)`, `target_type VARCHAR(80)`, `target_id VARCHAR(64)`, `description TEXT`, `ip_address VARCHAR(45)`, `created_at DATETIME(6)` | Supports IPv4 and IPv6 (`VARCHAR(45)`); append-only |

---

## 10. Recommended Django Application Architecture

### 10.1 Recommended MVP Django Apps (5 Core Apps)

Keep Phase 3 clean and manageable by starting with **five focused Django apps** inside `apps/`:

| Django App | MVP Tables Owned | Primary Responsibilities |
| :--- | :--- | :--- |
| **`core`** | *(None in MVP)* | Shared abstract `TimeStampedModel`, RBAC mixins/decorators (`role_required`, `AdminRequiredMixin`, `InstructorRequiredMixin`, `StudentRequiredMixin`), role-based home/dashboard redirect view, custom `403`/`404`/`500` error pages, shared file-upload validator helpers. |
| **`accounts`** | `users`, `user_profiles` | Custom `User` model (`AUTH_USER_MODEL = 'accounts.User'`), registration, login/logout, password change, profile editing, Admin user CRUD & role assignment. |
| **`courses`** | `categories`, `courses`, `modules`, `lessons` | Category management, Course CRUD & publishing workflow, ordered Module/Lesson authoring, catalog search/filter/pagination, validated attachment downloads. |
| **`enrollments`** | `enrollments`, `lesson_progress` | Student course enrollment, Admin roster management, lesson progress toggles, `recalculate_progress()` service, Instructor student-progress view. |
| **`assessments`** | `quizzes`, `questions`, `question_options`, `quiz_attempts`, `quiz_responses`, `assignments`, `submissions` | Quiz & MCQ authoring, attempt limits & auto-scoring engine, assignment creation, student submissions with late flagging, manual instructor grading, student/instructor gradebook views. |

### 10.2 Where SQL, Pandas, NumPy & OpenPyXL Fit (Clean Two-Step Option)

After the 5 core apps are working end-to-end:
- **`analytics` app (Phase 3b — Lightweight Addition):** Houses parameterized SQL queries (`sql/`), Pandas DataFrame cleaning/aggregation functions, and NumPy descriptive statistics (`mean`, `median`, `std`, percentiles, pass/fail rates) feeding Admin & Instructor dashboards.
- **`reports_excel` app (Phase 3b — Lightweight Addition):** Houses OpenPyXL formatted `.xlsx` workbook generators (Enrollment Report, Student Progress Report, Course Gradebook) and later bulk-import templates.
- **`notifications` app (Post-MVP):** Adds `announcements` and `notifications`.

### 10.3 How the Applications Interact

```mermaid
flowchart TD
    CORE["core (Base Models, RBAC Guards, Dashboards, Validators)"]
    ACC["accounts (users, user_profiles)"]
    CRS["courses (categories, courses, modules, lessons)"]
    ENR["enrollments (enrollments, lesson_progress)"]
    ASM["assessments (quizzes, assignments, grading)"]
    ANL["Phase 3b: analytics (SQL, Pandas, NumPy)"]
    XLS["Phase 3b: reports_excel (Pandas, OpenPyXL)"]

    CORE --> ACC
    CORE --> CRS
    CORE --> ENR
    CORE --> ASM

    ACC --> CRS
    ACC --> ENR
    ACC --> ASM

    CRS --> ENR
    CRS --> ASM
    ENR -. "checks active enrollment" .-> ASM

    ENR --> ANL
    ASM --> ANL
    CRS --> ANL
    ANL --> XLS
```

**Dependency Rule (Avoid Circular Imports):** Dependencies flow strictly **downward**:
`core` → `accounts` → `courses` → `enrollments` → `assessments` → `analytics` → `reports_excel`.

---

## 11. Future Database Enhancements

When scaling beyond the internship MVP, the schema can grow cleanly without breaking existing tables:

| Enhancement | Proposed Database Change |
| :--- | :--- |
| **Announcements & In-App Alerts** | Add `announcements` and `notifications` tables (Section 9.16). |
| **Excel & Security Auditing** | Add `import_export_logs` and `audit_logs` tables (Section 9.16). |
| **Multiple Assignment Resubmissions** | Change `UNIQUE(assignment_id, student_id)` on `submissions` to `(assignment_id, student_id, attempt_number)` to keep full submission history. |
| **PDF Completion Certificates** | Add `certificates` table (`id`, `enrollment_id FK UNIQUE`, `certificate_code UNIQUE`, `issued_at`, `pdf_path`). |
| **Discussion Forums / Q&A** | Add `discussion_threads` and `discussion_posts` linked to `courses` / `lessons`. |
| **Reusable Question Banks** | Add `question_bank_tags` and a `M:N` bridge table between `quizzes` and reusable `questions`. |
| **Multi-Select MCQ Questions** | Allow multiple correct options and replace `quiz_responses.selected_option_id` with a `quiz_response_options` bridge table. |
| **SQL Reporting Views** | Add read-only MySQL views (`vw_course_enrollment_summary`, `vw_student_gradebook`, `vw_pending_grading`) under `sql/` for cleaner analytics reuse. |

---

## 12. Design Decisions Requiring Approval

Before starting **Phase 3 (Development and Implementation)** and writing Django models/migrations, please review and approve these five decisions:

| # | Decision Topic | Options | Recommended Choice |
| :---: | :--- | :--- | :--- |
| **1** | **Custom `users` table vs. default `auth_user`** | **A:** Reset the currently empty default Django tables in `elearning_lms` and define custom `accounts.User` (`db_table = 'users'`) with a `role` field.<br>**B:** Keep Django's default `auth_user` and store `role` inside `user_profiles`. | **Option A** *(Strongly recommended — `elearning_lms` currently has no real data, and Django recommends setting `AUTH_USER_MODEL` before creating app models.)* |
| **2** | **MVP Scope Boundary (15 vs. 19 tables)** | **A:** Build **15 MVP tables** first, deferring `announcements`, `notifications`, `import_export_logs`, and `audit_logs`.<br>**B:** Build all **19 tables** upfront in Phase 3. | **Option A** *(Keeps internship scope realistic and easier to debug while delivering every core LMS workflow.)* |
| **3** | **`enrollments.progress_percent` Storage** | **A:** Store as a cached `DECIMAL(5,2)` column updated via one service function.<br>**B:** Compute dynamically via SQL/ORM query on every read (strictest 3NF). | **Option A** *(Makes progress sorting, dashboards, and Excel exports simpler and faster.)* |
| **4** | **SQL / Pandas / NumPy / OpenPyXL Timing** | **A:** Build the 5 core apps first, then add lightweight `analytics` and `reports_excel` apps in Phase 3b.<br>**B:** Embed Excel/analytics scripts directly inside `enrollments` and `assessments`. | **Option A** *(Cleaner separation of concerns and aligns with PRD Section 10.)* |
| **5** | **Quiz Question Style in MVP** | **A:** Single-choice MCQ only (one correct option per question).<br>**B:** Support both single-choice and multi-select checkboxes. | **Option A** *(Much simpler grading and UI for a beginner-friendly MVP; multi-select can be added later.)* |

---

*End of Database Design & MVP Architecture Document (v1.0) — No MySQL tables, migrations, or Django application code were modified to produce this document.*
