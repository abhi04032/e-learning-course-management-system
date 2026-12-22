# Product Requirements Document (PRD)

## E-Learning Course and Learning Management System (LMS)

| Document Attribute | Details |
| :--- | :--- |
| **Project Title** | E-Learning Course and Learning Management System (LMS) |
| **Document Type** | Product Requirements Document (PRD) |
| **Version** | 1.0 |
| **Date** | December 22, 2026 |
| **Document Status** | Draft — Baseline Requirements Specification |
| **Current Development Phase** | Phase 1: Requirement Analysis |
| **Project Type** | Internship Project |
| **Workspace / Repository** | `E-Learning-LMS` |
| **Primary Stack** | Python, Django, MySQL, SQL, Pandas, NumPy, OpenPyXL |
| **Development Environment** | Google Antigravity |
| **Version Control** | Git and GitHub |

---

## Implementation Status Legend

To maintain full transparency between planning and delivery, every phase, module, requirement, and deliverable in this document uses the following status labels:

| Status Label | Meaning |
| :--- | :--- |
| **Completed** | Finished, verified, and available in the workspace. |
| **In Progress** | Currently being drafted or executed. |
| **Planned** | Approved in requirements scope; design or implementation has **not** started yet. |
| **Deferred / Future** | Outside the current internship release; reserved for future enhancements. |

> **Current Workspace Notice:** As of version 1.0 of this PRD, **no Python/Django application files, MySQL database schemas, analytics scripts, Excel utilities, or automated tests have been implemented.** This PRD (`documentation/PRD.md`) is the initial Phase 1 deliverable.

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Project Overview](#2-project-overview)
3. [Problem Statement](#3-problem-statement)
4. [Project Objectives](#4-project-objectives)
5. [Project Scope](#5-project-scope)
6. [Target Users and User Roles](#6-target-users-and-user-roles)
7. [Functional Requirements](#7-functional-requirements)
8. [Non-Functional Requirements](#8-non-functional-requirements)
9. [Technology Stack](#9-technology-stack)
10. [System Architecture Overview](#10-system-architecture-overview)
11. [Database Requirements](#11-database-requirements)
12. [Main Project Modules](#12-main-project-modules)
13. [User Workflows](#13-user-workflows)
14. [Testing Requirements](#14-testing-requirements)
15. [Expected Outcomes](#15-expected-outcomes)
16. [Future Enhancements](#16-future-enhancements)
17. [Risks, Dependencies, and Mitigations](#17-risks-dependencies-and-mitigations)
18. [Revision History and Approval](#18-revision-history-and-approval)

---

## 1. Introduction

### 1.1 Purpose of the Document

This Product Requirements Document (PRD) defines the complete functional, non-functional, architectural, data, and testing requirements for the **E-Learning Course and Learning Management System (LMS)** internship project. It serves as the single source of truth guiding subsequent phases of design, development, integration testing, and final submission.

### 1.2 Intended Audience

| Audience | How This Document Is Used |
| :--- | :--- |
| **Internship Mentors / Evaluators** | Review scope, alignment with assigned technologies, phase discipline, and acceptance criteria. |
| **Project Developer (Intern)** | Guide database modeling, module implementation, analytics pipelines, testing, and documentation. |
| **Academic Reviewers** | Evaluate clarity of requirements, system engineering rigor, and separation of planned vs. completed work. |
| **Future Contributors** | Understand architecture, role permissions, schema design, and extension points. |

### 1.3 Definitions, Acronyms, and Abbreviations

| Term | Definition |
| :--- | :--- |
| **LMS** | Learning Management System — software platform for delivering, tracking, and administering courses and training. |
| **PRD** | Product Requirements Document. |
| **RBAC** | Role-Based Access Control — restricting system access according to assigned user roles (Admin, Instructor, Student). |
| **MVT** | Model–View–Template — Django's architectural design pattern. |
| **ORM** | Object-Relational Mapping — Django's layer for interacting with MySQL tables via Python classes. |
| **CRUD** | Create, Read, Update, and Delete database operations. |
| **KPI** | Key Performance Indicator — measurable metric evaluating learning or system outcomes. |
| **3NF** | Third Normal Form — relational database normalization standard reducing redundancy. |
| **UAT** | User Acceptance Testing — validating workflows from the perspective of target user roles. |

---

## 2. Project Overview

### 2.1 High-Level Description

The **E-Learning Course and Learning Management System (LMS)** is a planned web-based platform built with **Python** and **Django**, backed by a **MySQL** relational database. It will enable educational institutions, training teams, or internship programs to manage online courses, organize structured learning content (courses, modules, and lessons), handle student enrollments, administer quizzes and assignments, track learner progress, and generate data-driven analytical reports.

A distinguishing aspect of this internship project is its integrated **data processing and spreadsheet reporting capability**:

- **SQL** will drive structured relational querying, aggregations, and reporting views directly against MySQL.
- **Pandas** will handle tabular data cleaning, transformation, bulk import validation, and report dataset assembly.
- **NumPy** will compute statistical summaries, weighted scores, normalization, percentiles, and performance distributions.
- **OpenPyXL** will produce formatted, multi-sheet Microsoft Excel (`.xlsx`) workbooks and reusable import templates.

### 2.2 Official Five-Phase Development Roadmap

The project strictly follows the five official internship development phases:

| Phase | Phase Name | Primary Activities | Key Deliverables | Status |
| :---: | :--- | :--- | :--- | :---: |
| **1** | **Requirement Analysis** | Define problem statement, objectives, scope, roles, FR/NFR specifications, stack, and testing plan. | `documentation/PRD.md`, finalized scope sign-off | **In Progress** |
| **2** | **Data Collection and Database Design** | Gather sample datasets (courses, users, enrollments, quizzes), design normalized 3NF ER diagram, define SQL scripts, constraints, indexes, and Excel import templates. | ER Diagram, MySQL DDL/SQL scripts, sample CSV/XLSX datasets, data dictionary | **Planned** |
| **3** | **Development and Implementation** | Configure Django project and MySQL connection; build role-based modules, views, templates, forms, SQL queries, Pandas/NumPy analytics layer, and OpenPyXL Excel services. | Working Django web application, modular apps, analytics & Excel utilities, Git commit history | **Planned** |
| **4** | **Testing and Integration** | Execute unit, integration, RBAC/security, SQL accuracy, data-processing, Excel validation, and UAT test cases; resolve defects and verify end-to-end flows. | Test plan, test execution report, bug resolution log, integrated release build | **Planned** |
| **5** | **Documentation and Final Submission** | Finalize README, setup guide, user manual, SQL/analytics documentation, architecture notes, screenshots, and final internship presentation. | Complete documentation package, clean GitHub repository, final submission report | **Planned** |

### 2.3 High-Level Status Summary: Completed vs. Planned

| Category | Completed Items | Planned Items (Not Yet Built) |
| :--- | :--- | :--- |
| **Documentation** | None finalized yet (`PRD.md` currently created in Draft v1.0) | Setup Guide, Database Dictionary, API/Module Reference, Test Report, User Manual, Final Internship Report |
| **Database & Data** | None | MySQL schema creation, migrations, seed datasets, SQL analytical views/queries, Excel upload templates |
| **Application Code** | None | Django project scaffold, custom User/RBAC system, Course/Enrollment/Assessment/Notification apps, HTML/CSS/JS UI |
| **Analytics & Excel** | None | Pandas ETL/cleaning pipelines, NumPy statistical scoring engine, OpenPyXL formatted `.xlsx` report generators |
| **Testing & QA** | None | Automated test suite (`pytest` / Django `TestCase`), manual UAT checklists, security verification |
| **Version Control** | Workspace folder established | Git initialization, branching workflow, `.gitignore`, GitHub remote push, tagged final release |

---

## 3. Problem Statement

Traditional and ad-hoc online training workflows frequently rely on disconnected spreadsheets, shared folders, email threads, and manual grading sheets. This fragmented approach creates significant operational and analytical problems:

| Pain Point | Description & Impact | Proposed LMS Solution |
| :--- | :--- | :--- |
| **Scattered Learning Content** | Course materials, modules, and links are spread across folders and chats, causing confusion and inconsistent sequencing. | Centralized, structured hierarchy (`Category → Course → Module → Lesson`) with controlled publishing states. |
| **Manual Enrollment & Tracking** | Tracking who is enrolled in which course and which lessons they completed requires manual spreadsheet updates prone to human error. | Automated enrollment workflows and lesson-level progress tracking persisted in MySQL. |
| **Unstructured Assessments** | Distributing quizzes/assignments by email and manually tallying grades delays feedback and risks calculation mistakes. | Built-in quiz and assignment modules with automated MCQ scoring, manual grading workflows, and weighted score calculation. |
| **Lack of Actionable Analytics** | Raw records rarely yield quick insights into drop-off rates, average scores, score distributions, or at-risk learners. | Integrated SQL + Pandas + NumPy analytics layer generating KPIs, percentiles, distributions, and cohort summaries. |
| **Time-Consuming Excel Reporting** | Administrators and instructors spend hours manually formatting CSV exports into presentable Excel reports. | Automated Pandas + OpenPyXL export service generating styled, multi-sheet `.xlsx` reports and validated bulk-import templates. |
| **Weak Access Control** | Shared documents expose gradebooks, student details, and draft content to unauthorized users. | Strict RBAC enforcing distinct permissions for Admin, Instructor, and Student roles. |

---

## 4. Project Objectives

### 4.1 Primary Product Objectives

1. **Centralize Course Delivery:** Provide a unified Django web platform to create, categorize, publish, and consume structured online courses.
2. **Enforce Role-Based Governance:** Implement secure authentication and distinct RBAC permissions for **Admin**, **Instructor**, and **Student** roles.
3. **Streamline Learning & Assessment:** Support student enrollment, lesson progress tracking, quizzes, assignment submissions, and timely feedback.
4. **Automate Analytics:** Leverage **SQL**, **Pandas**, and **NumPy** to compute accurate, reproducible course, student, and assessment metrics.
5. **Simplify Excel Workflows:** Enable validated bulk data imports and styled multi-sheet `.xlsx` report exports using **Pandas** and **OpenPyXL**.

### 4.2 Technical and Internship Learning Objectives

- Gain practical proficiency in **Python** and **Django** MVT architecture, form validation, authentication, and modular app design.
- Design and manage a normalized **MySQL** relational database and write efficient, parameterized **SQL** queries.
- Apply **Pandas** and **NumPy** meaningfully within a real-world web application backend for data transformation and statistical analysis.
- Automate professional spreadsheet generation and template validation with **OpenPyXL**.
- Practice disciplined software engineering workflows using **Google Antigravity**, **Git**, and **GitHub** across all five development phases.

### 4.3 Measurable Success Criteria (Target KPIs — Planned Verification in Phase 4)

| KPI / Criterion | Target Threshold | Verification Method |
| :--- | :--- | :--- |
| **Role Workflow Coverage** | 100% of core `Must Have` workflows functional for Admin, Instructor, and Student | Phase 4 UAT & Integration Tests |
| **RBAC Enforcement** | 0 unauthorized access leaks across role-protected views | Security & RBAC Negative Test Suite |
| **Data & Statistical Accuracy** | 100% match between SQL aggregations, Pandas/NumPy calculations, and verified manual baseline datasets | Cross-check unit tests |
| **Excel Export Integrity** | All generated `.xlsx` reports open cleanly in Microsoft Excel / LibreOffice with correct sheets, headers, and formulas | Automated & manual OpenPyXL checks |
| **Bulk Import Resilience** | 100% of invalid rows rejected cleanly with clear row-level error feedback and no partial database corruption | Negative import tests & transaction rollback checks |
| **Page Response Time** | Typical dashboard/list pages load within ≤ 2 seconds on local test data (e.g., 500+ users, 50+ courses) | Phase 4 local benchmark check |

---

## 5. Project Scope

### 5.1 In-Scope Features (Internship Deliverable)

All items below are currently **Planned** and included in the baseline scope:

- User registration (student self-registration or admin-provisioned), login, logout, password change, and profile management.
- Strict RBAC for **Admin**, **Instructor**, and **Student** roles.
- Admin dashboard and governance controls (user management, course approval/archiving, category management, system summaries, audit logs).
- Instructor workspace for creating and managing courses, modules, lessons (text, downloadable documents, embedded/external video links), quizzes, assignments, and grading.
- Student portal for browsing published courses, enrolling/unenrolling, consuming lessons, marking progress, attempting quizzes, uploading assignments, and viewing grades.
- Course announcements and in-app notifications.
- Relational **MySQL** database with normalized schema, constraints, indexes, and sample seed data.
- **SQL** queries for reporting, filtering, enrollment statistics, and performance summaries.
- **Pandas & NumPy** analytics module (data cleaning, descriptive statistics, grade normalization, percentiles, completion rates, pass/fail rates, trend summaries).
- **Pandas & OpenPyXL** Excel operations (downloadable import templates, bulk import for users/enrollments/questions with row-level validation, formatted multi-sheet `.xlsx` exports for grades, attendance/progress, and course analytics).
- Responsive web interface using Django Templates, HTML5, CSS3, and lightweight JavaScript.
- Automated and manual testing across all modules during Phase 4.
- Complete project documentation and GitHub repository organization during Phase 5.

### 5.2 Out-of-Scope Features (Excluded from Current Release)

The following items are intentionally excluded to keep the internship timeline realistic and focused (see Section 16 for future roadmap):

- Commercial payment gateways, subscriptions, invoicing, or refund processing.
- Live video conferencing or built-in real-time streaming media servers (external video URLs such as YouTube/Vimeo links may be referenced instead).
- Native Android/iOS mobile applications.
- Microservices architecture or multi-tenant SaaS billing infrastructure.
- AI/LLM-powered tutoring chatbots, automated essay grading, or proctoring via webcam.
- SCORM/xAPI/LTI enterprise compliance standards.
- Real-time chat rooms or WebSocket-based messaging.
- Production cloud deployment with high-availability auto-scaling (local development and demo environment is the baseline target).

### 5.3 Assumptions and Constraints

**Assumptions:**
- The project runs on a local development machine configured with Python 3.x, MySQL 8.x (or compatible MySQL server), and Google Antigravity.
- Sample/synthetic data will be used for development, SQL verification, analytics testing, and demonstrations; no real personal data (PII) of students is required.
- Modern desktop web browsers (Chrome, Edge, Firefox) are used for testing and evaluation.

**Constraints:**
- Technology stack is fixed by internship requirements (Python, Django, MySQL, SQL, Pandas, NumPy, OpenPyXL, Google Antigravity, Git/GitHub).
- Timeline is bounded by the internship schedule across the five official development phases.
- Uploaded lesson files and student assignment submissions will be stored locally in Django `MEDIA_ROOT` during development with strict file-type and size limits.

---

## 6. Target Users and User Roles

The LMS serves three primary user roles, governed by RBAC.

### 6.1 Role Profiles

| Role | Description | Primary Goals | Key Restrictions |
| :--- | :--- | :--- | :--- |
| **Admin** | Platform administrator responsible for system governance, user onboarding, catalog oversight, and institutional reporting. | Manage users/roles, approve or archive courses, run bulk Excel imports, monitor platform KPIs, export comprehensive reports, review audit logs. | Should not inadvertently alter immutable audit logs; sensitive operations require confirmation and logging. |
| **Instructor** | Educator or trainer who designs curriculum content, teaches enrolled learners, evaluates assessments, and tracks class progress. | Create/edit courses, organize modules and lessons, publish quizzes/assignments, grade submissions, post announcements, view analytics and export gradebooks for **own courses only**. | Cannot manage global users/roles, access system audit logs, or edit/grade another instructor's courses. |
| **Student** | Learner who discovers courses, studies structured materials, completes evaluations, and tracks personal academic progress. | Browse published courses, enroll, study lessons, track completion percentage, attempt quizzes, submit assignments, view personal scores/feedback and notifications. | Cannot access draft/unpublished courses, instructor grading panels, other students' data, admin controls, or raw system exports. |

### 6.2 Role-Based Access Control (RBAC) Permissions Matrix

| Capability / Action | Admin | Instructor | Student |
| :--- | :---: | :---: | :---: |
| Sign in / Sign out / Edit own profile | Yes | Yes | Yes |
| Create, update, deactivate users & assign roles | Yes | No | No |
| Manage course categories | Yes | View Only | View Only |
| Create / edit / delete courses | Yes (All) | Yes (Own Only) | No |
| Approve / suspend / archive any course | Yes | No (Draft/Submit own) | No |
| Publish modules & lessons | Yes | Yes (Own Courses) | No |
| Browse published course catalog | Yes | Yes | Yes |
| Enroll / unenroll in published courses | Yes (Manage Any) | View Own Course Roster | Yes (Self) |
| Access lesson content & track progress | Yes | Yes (Own Courses) | Yes (Enrolled Only) |
| Create quizzes & assignments | Yes | Yes (Own Courses) | No |
| Attempt quizzes & submit assignments | No | No | Yes (Enrolled Only) |
| Grade submissions & provide feedback | Yes | Yes (Own Courses) | No |
| View grades & feedback | Yes (All) | Yes (Own Courses) | Yes (Own Only) |
| Post course / system announcements | Yes (Global & Course) | Yes (Own Courses) | Read Only |
| Access platform-wide analytics dashboard | Yes | No | No |
| Access course-level analytics (Pandas/NumPy) | Yes (All) | Yes (Own Courses) | Personal Progress Only |
| Run bulk Excel imports (users/enrollments/questions) | Yes | Limited (Own Questions) | No |
| Export formatted `.xlsx` reports (OpenPyXL) | Yes (All Reports) | Yes (Own Course Reports) | Optional (Own Transcript) |
| View system audit logs | Yes | No | No |

---

## 7. Functional Requirements

Priority follows the MoSCoW scale:
- **Must Have (M):** Essential for the internship MVP deliverable.
- **Should Have (S):** Strongly desirable; planned after core MVP flows are stable.
- **Could Have (C):** Helpful enhancement if schedule permits.

> **Note:** Every functional requirement listed below has status **Planned** (not yet implemented).

### 7.1 Authentication, Authorization & Account Management

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-AUTH-01` | Users shall be able to register a student account with validated email, username, and strong password. | Student | M | Planned |
| `FR-AUTH-02` | Users shall authenticate securely using Django session-based login and logout. | All | M | Planned |
| `FR-AUTH-03` | The system shall redirect authenticated users to their respective role dashboard (Admin, Instructor, or Student). | All | M | Planned |
| `FR-AUTH-04` | Users shall be able to view and update their profile details (name, bio, phone, avatar/photo) and change their password. | All | M | Planned |
| `FR-AUTH-05` | Every protected URL/view shall enforce server-side authentication and RBAC authorization, returning HTTP `403 Forbidden` or redirecting appropriately for unauthorized access. | All | M | Planned |
| `FR-AUTH-06` | Deactivated user accounts shall be blocked from logging in while preserving their historical records in MySQL. | Admin | M | Planned |

### 7.2 User & Role Administration

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-USR-01` | Admin shall create, view, search, filter, update, and activate/deactivate Admin, Instructor, and Student accounts. | Admin | M | Planned |
| `FR-USR-02` | Admin shall assign or update roles for users with changes recorded in the audit log. | Admin | M | Planned |
| `FR-USR-03` | Admin shall view detailed per-user summaries (enrolled courses for students; assigned/created courses for instructors). | Admin | S | Planned |

### 7.3 Course & Curriculum Management

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-CRS-01` | Admin shall perform CRUD operations on course categories (e.g., Programming, Data Science, Web Development). | Admin | M | Planned |
| `FR-CRS-02` | Instructors (and Admins) shall create, edit, and organize courses with title, code, slug, category, description, level, duration, thumbnail, max capacity (optional), and status (`Draft`, `Published`, `Archived`). | Admin, Instructor | M | Planned |
| `FR-CRS-03` | Instructors shall structure courses into ordered **Modules** and ordered **Lessons** within each module. | Admin, Instructor | M | Planned |
| `FR-CRS-04` | Lessons shall support rich text content, external video URL references, and downloadable resource attachments (validated file types such as PDF, PPTX, DOCX, TXT). | Admin, Instructor | M | Planned |
| `FR-CRS-05` | Users shall search, filter (by category, difficulty level, instructor, status), and sort the course catalog with pagination. | All | M | Planned |
| `FR-CRS-06` | Admin shall be able to approve, publish, unpublish, or archive any course to maintain catalog quality. | Admin | S | Planned |

### 7.4 Enrollment & Learning Progress Tracking

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-ENR-01` | Students shall be able to enroll in any published course (preventing duplicate active enrollments via unique database constraint). | Student | M | Planned |
| `FR-ENR-02` | Students shall be able to unenroll from a course (or drop status recorded without deleting historical attempts). | Student | S | Planned |
| `FR-ENR-03` | Admin shall be able to manually enroll or remove students from courses and view full enrollment rosters. | Admin | M | Planned |
| `FR-ENR-04` | Enrolled students shall be able to mark lessons as completed/incomplete, recording completion timestamps. | Student | M | Planned |
| `FR-ENR-05` | The system shall dynamically calculate and display each student's course completion percentage (`completed_lessons / total_published_lessons × 100`). | Student, Instructor, Admin | M | Planned |
| `FR-ENR-06` | Instructors shall view enrollment lists and individual lesson progress for students in their own courses. | Instructor | M | Planned |

### 7.5 Assignments, Quizzes & Grading

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-ASM-01` | Instructors shall create quizzes linked to a course/module with configurable title, time limit (optional), passing score percentage, max attempts, and availability dates. | Admin, Instructor | M | Planned |
| `FR-ASM-02` | Instructors shall add, edit, reorder, and delete multiple-choice questions (MCQs) and answer options with point weights. | Admin, Instructor | M | Planned |
| `FR-ASM-03` | Enrolled students shall attempt quizzes and receive automated scoring immediately upon submission, respecting max-attempt limits. | Student | M | Planned |
| `FR-ASM-04` | Instructors shall create assignments with instructions, due date, maximum marks, and optional weightage. | Admin, Instructor | M | Planned |
| `FR-ASM-05` | Enrolled students shall submit assignment responses (text and/or validated file upload) with automatic late-submission flagging. | Student | M | Planned |
| `FR-ASM-06` | Instructors shall review submissions, assign scores within valid bounds (`0..max_marks`), enter qualitative feedback, and mark status as `Graded`. | Admin, Instructor | M | Planned |
| `FR-ASM-07` | Students shall view their own quiz scores, attempt history, assignment grades, and instructor feedback in one gradebook view. | Student | M | Planned |
| `FR-ASM-08` | The system shall calculate an overall weighted course score per student combining quizzes and assignments (configurable weights). | All (scoped) | S | Planned |

### 7.6 Analytics & Data Processing (SQL, Pandas, NumPy)

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-ANL-01` | The system shall execute parameterized SQL queries against MySQL to retrieve enrollment counts, active learners, completion ratios, and pending grading counts. | Admin, Instructor | M | Planned |
| `FR-ANL-02` | A dedicated Pandas analytics service shall transform query outputs into cleaned DataFrames for course-wise, category-wise, and student-wise aggregation. | Admin, Instructor | M | Planned |
| `FR-ANL-03` | A NumPy statistical service shall compute descriptive statistics for assessment scores: mean, median, standard deviation, min, max, quartiles/percentiles (25th/50th/75th/90th), and pass/fail rates. | Admin, Instructor | M | Planned |
| `FR-ANL-04` | The analytics service shall identify grade distributions (histogram bins such as A/B/C/D/F) and flag at-risk learners (e.g., low completion or scores below threshold). | Admin, Instructor | S | Planned |
| `FR-ANL-05` | Analytics views shall support filtering by date range, category, and course, rendering clean summary tables and visual charts in the dashboard. | Admin, Instructor | S | Planned |

### 7.7 Excel Import & Export Operations (Pandas & OpenPyXL)

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-XLS-01` | The system shall provide downloadable, pre-formatted `.xlsx` templates (with column headers, instructions sheet, and sample row) for bulk imports of Users, Enrollments, and Quiz Questions. | Admin, Instructor (Questions) | M | Planned |
| `FR-XLS-02` | Authorized users shall upload `.xlsx` or `.csv` files; Pandas shall read, clean (whitespace/type normalization, duplicate checks), and validate every row against business and schema rules before database insertion. | Admin, Instructor (Questions) | M | Planned |
| `FR-XLS-03` | Bulk imports shall execute within atomic database transactions (or clearly specified partial/skip policy with preview) and return a structured summary listing total rows, imported count, failed count, and row-level error messages. | Admin, Instructor | M | Planned |
| `FR-XLS-04` | The system shall export professionally formatted `.xlsx` reports using Pandas and OpenPyXL, including: (a) Course Enrollment Report, (b) Student Progress Report, (c) Course Gradebook Report, and (d) Platform Analytics Summary Report. | Admin, Instructor (scoped) | M | Planned |
| `FR-XLS-05` | Exported `.xlsx` files shall include styled headers, auto-adjusted column widths, borders, frozen header panes, number/percentage formatting, summary KPI sheet, Excel formulas (e.g., `AVERAGE`, `COUNTIF`), and conditional formatting for pass/fail or completion highlights. | Admin, Instructor | S | Planned |
| `FR-XLS-06` | All import and export actions shall be logged in an `import_export_logs` table (user, action type, filename, status, row counts, timestamp). | Admin | S | Planned |

### 7.8 Notifications & Announcements

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-NTF-01` | Admins shall publish platform-wide announcements; Instructors shall publish course-specific announcements. | Admin, Instructor | S | Planned |
| `FR-NTF-02` | The system shall generate in-app notifications for key events (enrollment confirmation, new announcement, graded assignment, upcoming deadline reminder). | All | S | Planned |
| `FR-NTF-03` | Users shall view unread notification counts and mark notifications as read. | All | S | Planned |

### 7.9 Reporting & Dashboard Views

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-DSH-01` | **Admin Dashboard:** Display total users by role, published/draft courses, total enrollments, overall completion rate, recent activity, and quick links to Excel reports. | Admin | M | Planned |
| `FR-DSH-02` | **Instructor Dashboard:** Display owned courses, enrolled learner count, pending submissions to grade, course average scores, and quick Excel export buttons. | Instructor | M | Planned |
| `FR-DSH-03` | **Student Dashboard:** Display enrolled courses with progress bars, pending assignments/quizzes, recent grades, and latest announcements. | Student | M | Planned |

### 7.10 Audit Logging & System Administration

| ID | Requirement Description | Target Role(s) | Priority | Status |
| :--- | :--- | :--- | :---: | :---: |
| `FR-AUD-01` | Critical actions (role changes, user deactivation, course archival, bulk imports, report exports) shall generate immutable audit log entries storing actor, action, target entity, timestamp, and summary details. | Admin | S | Planned |
| `FR-AUD-02` | Django Admin interface shall be customized with search, filters, and read-only safeguards as a secondary administrative tool. | Admin | C | Planned |

---

## 8. Non-Functional Requirements

All non-functional targets below are **Planned** and will be verified during Phase 4.

| ID | Category | Requirement | Target / Standard | Status |
| :--- | :--- | :--- | :--- | :---: |
| `NFR-01` | **Performance** | Typical list, catalog, and dashboard pages shall load quickly under expected internship demo loads. | ≤ 2.0 seconds (500+ users, 50+ courses, 2,000+ enrollments) | Planned |
| `NFR-02` | **Performance** | Bulk Excel import (up to 1,000 rows) and formatted `.xlsx` report generation shall complete without request timeout. | ≤ 10 seconds | Planned |
| `NFR-03` | **Security** | Passwords shall be hashed securely using Django's built-in password hashers (PBKDF2 / Argon2) and never stored in plaintext. | OWASP password hygiene | Planned |
| `NFR-04` | **Security** | Protection against SQL Injection (parameterized queries / ORM only), XSS (auto-escaped templates), CSRF (Django CSRF middleware), and unauthorized IDOR access. | Zero critical vulnerabilities | Planned |
| `NFR-05` | **Security** | Sensitive configuration (`SECRET_KEY`, MySQL credentials, `DEBUG`) shall be loaded from environment variables (`.env`), never committed to GitHub. | Verified via `.gitignore` and review | Planned |
| `NFR-06` | **Security** | File uploads (lesson resources, assignments, Excel imports) shall validate allowed extensions, MIME types, and maximum file sizes. | e.g., max 10 MB per file | Planned |
| `NFR-07` | **Data Integrity** | MySQL InnoDB tables shall enforce primary keys, foreign keys, `UNIQUE` constraints, `NOT NULL`, and `CHECK` constraints (where supported), wrapping multi-step updates in transactions. | 100% referential integrity | Planned |
| `NFR-08` | **Usability** | Clean, intuitive, responsive UI supporting desktop and tablet viewports with consistent navigation, inline form validation, and clear feedback messages. | ≥ 1280px desktop primary; ≥ 768px tablet usable | Planned |
| `NFR-09` | **Reliability** | Graceful error handling with user-friendly `403`, `404`, and `500` pages, server-side logging, and verified MySQL backup/restore procedure. | Zero unhandled tracebacks in demo mode | Planned |
| `NFR-10` | **Maintainability** | Modular Django apps, PEP 8 Python style, clear separation of views/forms/services/SQL/analytics, and comprehensive docstrings. | Consistent modular structure | Planned |
| `NFR-11` | **Compatibility** | Cross-browser compatibility across modern evergreen browsers; exported `.xlsx` files compatible with Microsoft Excel (2016+) and LibreOffice Calc. | Chrome, Edge, Firefox; `.xlsx` OOXML | Planned |
| `NFR-12` | **Portability** | Reproducible setup instructions (`requirements.txt`, `.env.example`, migrations, seed script) so evaluators can run the project cleanly from GitHub. | Fresh-clone setup verified in Phase 5 | Planned |

---

## 9. Technology Stack

### 9.1 Core Internship-Specified Technology Stack

| Layer / Purpose | Technology | Role in This LMS Project | Status |
| :--- | :--- | :--- | :---: |
| **Programming Language** | **Python** | Core backend programming language for web logic, data processing, Excel automation, and testing. | Specified (Planned) |
| **Web Framework** | **Django** | Full-stack MVT web framework handling routing, authentication, RBAC, forms, templates, ORM, migrations, and security middleware. | Specified (Planned) |
| **Relational Database** | **MySQL** | Persistent relational storage (InnoDB, `utf8mb4`) for users, courses, enrollments, progress, assessments, notifications, and logs. | Specified (Planned) |
| **Database Query Language** | **SQL** | Direct parameterized SQL queries, joins, CTEs/subqueries, aggregations, and reporting views for analytics and complex lookups. | Specified (Planned) |
| **Data Processing** | **Pandas** | Tabular ETL, bulk Excel/CSV import cleaning & validation, grouping, pivot summaries, missing-value handling, and report preparation. | Specified (Planned) |
| **Numerical Computing** | **NumPy** | Statistical computations on score/progress arrays (mean, median, std dev, percentiles, weighted grades, normalization, binning). | Specified (Planned) |
| **Excel Automation** | **OpenPyXL** | Generation of styled multi-sheet `.xlsx` workbooks, cell formatting, borders, column sizing, Excel formulas, conditional formatting, and import templates. | Specified (Planned) |
| **Development Environment** | **Google Antigravity** | Primary AI-assisted IDE/workspace for project planning, coding, refactoring, testing, and documentation. | Specified (Active) |
| **Version Control** | **Git & GitHub** | Source code versioning, feature branching, structured commits, backup, and final project repository submission. | Specified (Planned) |

### 9.2 Proposed Supporting Tools (To Be Finalized in Phases 2–3)

| Purpose | Proposed Tool / Library | Rationale |
| :--- | :--- | :--- |
| **MySQL DB Driver** | `mysqlclient` (or `PyMySQL`) | Connects Django and SQL execution layer to MySQL server. |
| **Environment Variables** | `python-dotenv` | Keeps secrets and DB credentials out of version control. |
| **Frontend UI** | HTML5, CSS3, Bootstrap 5, Vanilla JS | Clean, responsive dashboards without unnecessary SPA build complexity. |
| **Dashboard Charts** | Chart.js (fed by Pandas/NumPy JSON data) | Lightweight interactive bar/line/doughnut charts on analytics pages. |
| **Image Handling** | `Pillow` | Supports course thumbnails and optional user profile avatars in Django `ImageField`. |
| **Automated Testing** | Django `TestCase` / `pytest` | Unit, integration, RBAC, analytics, and Excel validation tests. |

### 9.3 Dedicated Role of SQL, Pandas, NumPy, and OpenPyXL

Rather than forcing libraries unnecessarily, each data tool has a distinct, cohesive responsibility in the LMS:

- **SQL (MySQL):** Performs relational filtering, multi-table `JOIN`s, `GROUP BY` aggregations, and reporting views directly inside MySQL (minimizing Python memory overhead).
- **Pandas:** Ingests uploaded spreadsheets (`read_excel` / `read_csv`) for schema validation, duplicate removal, and cleaning; consumes SQL result sets (`read_sql` / DataFrame creation) to pivot, merge, and shape structured report tables.
- **NumPy:** Operates on numeric score and completion arrays extracted from Pandas to compute statistical KPIs (`mean`, `median`, `std`, `percentile`, `histogram` bins, weighted dot-product scores, pass/fail boolean masks).
- **OpenPyXL:** Consumes Pandas-prepared DataFrames to write polished, presentation-ready `.xlsx` workbooks with branded title headers, summary KPI sheets, embedded formulas, auto-fit columns, number formats, frozen panes, and conditional color rules.

---

## 10. System Architecture Overview

### 10.1 Architectural Pattern

The project will follow **Django's MVT (Model–View–Template)** pattern augmented with a dedicated **Service Layer** so business logic, SQL queries, Pandas/NumPy analytics, and OpenPyXL Excel handling remain cleanly decoupled from HTTP views.

```mermaid
flowchart TD
    subgraph Client["Presentation Layer (Web Browser)"]
        A["Admin User"]
        I["Instructor User"]
        S["Student User"]
    end

    subgraph Django["Django Application Layer"]
        MW["Middleware: Session, Auth, CSRF, RBAC Guards"]
        Views["Views & Templates (HTML5, CSS3, Bootstrap, Chart.js)"]
        Forms["Django Forms & Input Validators"]
        subgraph Services["Business, Analytics & Excel Services"]
            CoreSvc["Course, Enrollment & Assessment Services"]
            AnlSvc["Analytics Service (Pandas & NumPy)"]
            XlsSvc["Excel Service (Pandas & OpenPyXL)"]
        end
        DAL["Data Access Layer: Django ORM + Parameterized SQL"]
    end

    subgraph Data["Persistence Layer"]
        DB[("MySQL Database (InnoDB, utf8mb4)")]
        FS["Local Media Storage (Lesson Files, Submissions, Temp XLSX)"]
    end

    A --> MW
    I --> MW
    S --> MW
    MW --> Views
    Views --> Forms
    Forms --> CoreSvc
    Views --> AnlSvc
    Views --> XlsSvc
    CoreSvc --> DAL
    AnlSvc --> DAL
    XlsSvc --> AnlSvc
    XlsSvc --> DAL
    DAL --> DB
    CoreSvc --> FS
    XlsSvc --> FS
```

### 10.2 Layer Responsibilities

| Layer | Responsibilities |
| :--- | :--- |
| **Presentation Layer** | Role-specific responsive HTML templates, forms, tables, pagination controls, progress bars, flash messages, and summary charts. |
| **Routing & Middleware** | URL dispatching, session validation, CSRF enforcement, role-checking decorators/mixins, and error handling (`403`/`404`/`500`). |
| **Service Layer** | Pure Python business logic: enrollment rules, completion percentage calculation, quiz auto-grading, weighted score calculation, audit logging. |
| **Analytics & Excel Layer** | Parameterized SQL reporting queries, Pandas DataFrame ETL/validation, NumPy statistical analysis, and OpenPyXL formatted workbook creation. |
| **Data Access Layer** | Django ORM models for CRUD/transactions plus carefully parameterized raw SQL queries / MySQL views for complex analytics. |
| **Persistence Layer** | MySQL relational database (source of truth) and validated local file storage (`MEDIA_ROOT`) for uploaded attachments. |

### 10.3 Planned Repository Structure (Target for Phase 3)

*(Illustrative blueprint only — none of these Python files or app folders exist yet.)*

```text
E-Learning-LMS/
├── documentation/
│   └── PRD.md                  # Current Phase 1 artifact
├── config/                     # (Planned) Django project settings, URLs, WSGI/ASGI
├── apps/                       # (Planned) Modular Django applications
│   ├── core/                   # Shared mixins, base models, error views, audit logs
│   ├── accounts/               # Custom User model, RBAC, Auth, Profiles
│   ├── courses/                # Categories, Courses, Modules, Lessons
│   ├── enrollments/            # Enrollments & Lesson Progress tracking
│   ├── assessments/            # Quizzes, Questions, Attempts, Assignments, Submissions
│   ├── analytics/              # SQL queries, Pandas ETL, NumPy statistics, dashboards
│   ├── reports_excel/          # OpenPyXL templates, bulk import & styled exports
│   └── notifications/          # Announcements & in-app notifications
├── templates/                  # (Planned) Role-based HTML templates
├── static/                     # (Planned) CSS, JS, images
├── media/                      # (Planned, gitignored) Local uploads
├── sql/                        # (Planned) Standalone DDL, analytical queries & views
├── sample_data/                # (Planned) Synthetic CSV/XLSX demo datasets
├── tests/                      # (Planned) Unit, integration, analytics & Excel tests
├── requirements.txt            # (Planned) Python dependencies
├── .env.example                # (Planned) Environment variable template
├── .gitignore                  # (Planned) Exclude .env, media, caches, IDE files
└── README.md                   # (Planned) Project overview & setup instructions
```

---

## 11. Database Requirements

### 11.1 Database Engine & Design Standards

- **Database Engine:** MySQL 8.x (InnoDB storage engine for ACID transactions and foreign key enforcement).
- **Character Set & Collation:** `utf8mb4` / `utf8mb4_unicode_ci` for full Unicode support.
- **Normalization:** Normalized to **3NF** to eliminate update/delete anomalies while maintaining clean join paths for SQL analytics.
- **Naming Convention:** Lowercase `snake_case` table and column names (e.g., `lesson_progress`, `submitted_at`).
- **Audit Timestamps:** Core entities include `created_at` and `updated_at` (`DATETIME`).
- **Integrity Rules:** Explicit foreign keys (`ON DELETE RESTRICT` or `CASCADE` chosen deliberately per entity), `UNIQUE` composite constraints (e.g., `(student_id, course_id)` on `enrollments`), and `NOT NULL` defaults.
- **Indexing:** B-tree indexes on foreign keys, status fields, email/username, course slug, `enrolled_at`, and `submitted_at` to accelerate filtering and SQL aggregations.

### 11.2 Proposed Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ COURSES : "instructs"
    USERS ||--o{ ENROLLMENTS : "enrolls"
    USERS ||--o{ QUIZ_ATTEMPTS : "attempts"
    USERS ||--o{ SUBMISSIONS : "submits"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ AUDIT_LOGS : "performs"
    USERS ||--o{ IMPORT_EXPORT_LOGS : "runs"

    CATEGORIES ||--o{ COURSES : "classifies"
    COURSES ||--o{ MODULES : "contains"
    MODULES ||--o{ LESSONS : "includes"
    COURSES ||--o{ ENROLLMENTS : "tracks"
    ENROLLMENTS ||--o{ LESSON_PROGRESS : "records"
    LESSONS ||--o{ LESSON_PROGRESS : "completed_by"

    COURSES ||--o{ QUIZZES : "has"
    QUIZZES ||--o{ QUESTIONS : "contains"
    QUESTIONS ||--o{ QUESTION_OPTIONS : "offers"
    QUIZZES ||--o{ QUIZ_ATTEMPTS : "receives"
    QUIZ_ATTEMPTS ||--o{ QUIZ_RESPONSES : "captures"

    COURSES ||--o{ ASSIGNMENTS : "includes"
    ASSIGNMENTS ||--o{ SUBMISSIONS : "collects"
    COURSES ||--o{ ANNOUNCEMENTS : "publishes"
```

### 11.3 Planned Core Tables Specification

*(Exact column types and DDL scripts will be finalized in Phase 2: Data Collection and Database Design.)*

| Table Name | Purpose | Primary Key | Key Columns & Foreign Keys | Constraints / Notes | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `users` | Custom user account table supporting all 3 roles | `id` | `username`, `email`, `password`, `first_name`, `last_name`, `role` (`ADMIN`/`INSTRUCTOR`/`STUDENT`), `is_active`, `date_joined` | `UNIQUE(email)`, `UNIQUE(username)`; index on `role` | Planned |
| `user_profiles` | Extended user metadata | `id` | `user_id` (FK), `bio`, `phone`, `avatar_path`, `department_or_title`, `updated_at` | `UNIQUE(user_id)` (1-to-1 with `users`) | Planned |
| `categories` | Course subject categories | `id` | `name`, `slug`, `description`, `is_active` | `UNIQUE(name)`, `UNIQUE(slug)` | Planned |
| `courses` | Master course catalog records | `id` | `category_id` (FK), `instructor_id` (FK → `users`), `course_code`, `title`, `slug`, `description`, `level`, `status` (`DRAFT`/`PUBLISHED`/`ARCHIVED`), `duration_hours`, `thumbnail_path`, `created_at`, `updated_at` | `UNIQUE(course_code)`, `UNIQUE(slug)`; index on `(status, category_id)` | Planned |
| `modules` | Ordered sections inside a course | `id` | `course_id` (FK), `title`, `description`, `order_index`, `is_published` | `UNIQUE(course_id, order_index)` | Planned |
| `lessons` | Individual learning units inside a module | `id` | `module_id` (FK), `title`, `lesson_type` (`TEXT`/`VIDEO_LINK`/`DOCUMENT`), `content`, `video_url`, `attachment_path`, `duration_minutes`, `order_index`, `is_published` | `UNIQUE(module_id, order_index)` | Planned |
| `enrollments` | Student-to-course enrollment mapping | `id` | `student_id` (FK → `users`), `course_id` (FK), `status` (`ACTIVE`/`COMPLETED`/`DROPPED`), `enrolled_at`, `completed_at`, `progress_percent` | `UNIQUE(student_id, course_id)`; index on `(course_id, status)` | Planned |
| `lesson_progress` | Tracks lesson completion per enrollment | `id` | `enrollment_id` (FK), `lesson_id` (FK), `is_completed`, `completed_at`, `last_accessed_at` | `UNIQUE(enrollment_id, lesson_id)` | Planned |
| `quizzes` | Assessment quizzes bound to a course or module | `id` | `course_id` (FK), `module_id` (FK nullable), `title`, `instructions`, `pass_percent`, `max_attempts`, `time_limit_minutes`, `weight_percent`, `is_published`, `available_from`, `available_until` | Validates `pass_percent` in `[0, 100]` | Planned |
| `questions` | Questions belonging to a quiz | `id` | `quiz_id` (FK), `question_text`, `points`, `order_index` | `points > 0` | Planned |
| `question_options` | Multiple-choice options per question | `id` | `question_id` (FK), `option_text`, `is_correct`, `order_index` | At least one correct option validated on save | Planned |
| `quiz_attempts` | Each student's attempt at a quiz | `id` | `quiz_id` (FK), `student_id` (FK → `users`), `attempt_number`, `score_obtained`, `max_score`, `percentage`, `passed`, `started_at`, `submitted_at` | `UNIQUE(quiz_id, student_id, attempt_number)` | Planned |
| `quiz_responses` | Selected option(s) per question in an attempt | `id` | `attempt_id` (FK), `question_id` (FK), `selected_option_id` (FK), `is_correct`, `points_awarded` | `UNIQUE(attempt_id, question_id)` | Planned |
| `assignments` | Coursework assignments requiring submission | `id` | `course_id` (FK), `module_id` (FK nullable), `title`, `instructions`, `max_marks`, `weight_percent`, `due_date`, `is_published` | `max_marks > 0` | Planned |
| `submissions` | Student assignment submissions & grading | `id` | `assignment_id` (FK), `student_id` (FK → `users`), `submission_text`, `file_path`, `submitted_at`, `is_late`, `status` (`SUBMITTED`/`GRADED`/`RESUBMIT_REQ`), `marks_obtained`, `feedback`, `graded_by_id` (FK nullable), `graded_at` | `UNIQUE(assignment_id, student_id)` | Planned |
| `announcements` | Global or course-level notices | `id` | `course_id` (FK nullable = global), `author_id` (FK → `users`), `title`, `body`, `created_at` | Index on `(course_id, created_at)` | Planned |
| `notifications` | In-app notifications per user | `id` | `recipient_id` (FK → `users`), `title`, `message`, `notification_type`, `related_url`, `is_read`, `created_at` | Index on `(recipient_id, is_read)` | Planned |
| `import_export_logs` | Tracks bulk Excel imports and exports | `id` | `performed_by_id` (FK → `users`), `operation_type` (`IMPORT`/`EXPORT`), `entity_type`, `file_name`, `total_rows`, `success_rows`, `failed_rows`, `status`, `error_summary`, `created_at` | Auditability for Excel workflows | Planned |
| `audit_logs` | Security & administrative activity trail | `id` | `actor_id` (FK → `users`, nullable), `action`, `target_type`, `target_id`, `description`, `ip_address`, `created_at` | Append-only logical rule | Planned |

### 11.4 Planned SQL Reporting Queries & Views

Dedicated parameterized SQL queries (and optional MySQL `VIEW`s) will be authored in Phase 2/3 under `sql/` to support:

1. **Course Enrollment Summary:** Total, active, completed, and dropped enrollments per course and category.
2. **Completion Funnel Query:** Lessons published vs. lessons completed per student and course.
3. **Assessment Score Extract:** Flat relational extract joining `users`, `courses`, `enrollments`, `quiz_attempts` (best/latest attempt), and `submissions` for ingestion into Pandas/NumPy.
4. **Pending Grading Queue:** Count and details of ungraded assignment submissions grouped by instructor and course.
5. **At-Risk Learner Query:** Active students with low completion rate (e.g., < 30%) or failing average scores (< pass threshold) over a given period.
6. **Monthly Enrollment Trend:** Time-series enrollment and completion counts grouped by `YEAR(enrolled_at), MONTH(enrolled_at)`.

---

## 12. Main Project Modules

| Module / Django App | Primary Responsibilities | Key Dependencies | Status |
| :--- | :--- | :--- | :---: |
| **`core`** | Shared base models, role-guard decorators/mixins, pagination utilities, custom error pages (`403`/`404`/`500`), audit logging helpers. | Django | Planned |
| **`accounts`** | Custom User model (Admin/Instructor/Student), registration, login/logout, password change, profile management, Admin user CRUD. | `core`, MySQL | Planned |
| **`courses`** | Category CRUD, Course CRUD, publishing workflow, Module & Lesson management, catalog search/filter/sort, attachment validation. | `accounts`, `core` | Planned |
| **`enrollments`** | Student enrollment/unenrollment, Admin roster management, lesson progress toggles, course completion percentage calculation. | `accounts`, `courses` | Planned |
| **`assessments`** | Quiz/Question/Option authoring, timed/limited-attempt quiz engine, auto-scoring, assignment creation, student submissions, instructor grading, weighted gradebook. | `courses`, `enrollments` | Planned |
| **`analytics`** | Parameterized SQL reporting queries, Pandas DataFrame ETL/pivots, NumPy statistical engine (mean, median, std, percentiles, distributions), role dashboards & Chart.js JSON endpoints. | `enrollments`, `assessments`, MySQL, SQL, Pandas, NumPy | Planned |
| **`reports_excel`** | Downloadable `.xlsx` templates, Pandas validation/cleaning pipeline for bulk imports, atomic ingestion, OpenPyXL formatted multi-sheet `.xlsx` exports, `import_export_logs`. | `accounts`, `courses`, `enrollments`, `assessments`, `analytics`, Pandas, OpenPyXL | Planned |
| **`notifications`** | Global and course announcements, event-driven in-app notifications, read/unread management. | `accounts`, `courses`, `enrollments`, `assessments` | Planned |

---

## 13. User Workflows

### 13.1 Admin Workflow

1. Sign in and land on the **Admin Dashboard** (KPIs: users by role, courses, enrollments, completion rate, recent logs).
2. Provision or manage **Instructor** and **Student** accounts (individually or via bulk `.xlsx` template upload validated by Pandas).
3. Create and organize **Course Categories**.
4. Review Instructor-created courses; approve/publish or archive courses as needed.
5. Oversee platform enrollments and post global announcements.
6. Open **Platform Analytics** to inspect SQL/Pandas/NumPy metrics (enrollment trends, completion ratios, grade distributions, at-risk learners).
7. Generate and download formatted multi-sheet **OpenPyXL `.xlsx` reports** (e.g., Institution Summary, Enrollment Roster, Gradebook).
8. Inspect `audit_logs` and `import_export_logs` for governance traceability.

### 13.2 Instructor Workflow

1. Sign in and land on the **Instructor Dashboard** (owned courses, total learners, pending grading queue, course averages).
2. Create a new course in `Draft` status with category, description, level, and thumbnail.
3. Build curriculum by adding ordered **Modules** and **Lessons** (text, video link, downloadable files).
4. Author **Quizzes** (manually or via bulk `.xlsx` question import) and **Assignments** with due dates, marks, and weights.
5. Publish the course (or submit for Admin approval if governance mode is enabled).
6. Monitor enrolled student rosters and lesson completion progress; post course announcements.
7. Grade pending assignment submissions with numeric marks and constructive feedback (triggering student notifications).
8. Review course-specific **Pandas/NumPy Analytics** (mean, median, std dev, percentiles, pass rate) and export the **Styled Course Gradebook `.xlsx`**.

### 13.3 Student Workflow

```mermaid
flowchart LR
    R["Register / Login"] --> B["Browse & Filter Published Courses"]
    B --> E["Enroll in Course"]
    E --> L["Study Modules & Lessons"]
    L --> P["Mark Lessons Completed"]
    P --> Q["Attempt Quiz (Auto-Graded)"]
    P --> A["Submit Assignment (Instructor-Graded)"]
    Q --> G["View Grades, Feedback & Progress %"]
    A --> G
    G --> C["Complete All Required Items"]
```

1. Register a Student account (or use Admin-provisioned credentials) and log in to the **Student Dashboard**.
2. Browse, search, and filter published courses by category and level.
3. Enroll in selected course(s).
4. Study sequential modules and lessons; download attached resources and mark lessons complete.
5. Attempt quizzes (within attempt/time limits) and receive immediate auto-calculated scores.
6. Upload/submit assignments prior to due date (late submissions clearly flagged).
7. Check in-app notifications, announcements, grades, instructor feedback, and overall completion percentage.

### 13.4 Data Analytics & Excel Reporting Sequence

```mermaid
sequenceDiagram
    actor User as Admin / Instructor
    participant View as Django View
    participant SQL as MySQL (SQL Queries)
    participant PD as Pandas ETL
    participant NP as NumPy Stats Engine
    participant XL as OpenPyXL Formatter

    User->>View: Request Course Report (.xlsx)
    View->>View: Verify Auth & RBAC Scope
    View->>SQL: Execute Parameterized SQL Query
    SQL-->>View: Relational Result Rows
    View->>PD: Load & Clean DataFrame (types, nulls, pivots)
    PD->>NP: Pass Numeric Arrays (scores, completion %)
    NP-->>PD: Return Mean, Median, Std Dev, Percentiles, Pass Rate
    PD-->>XL: Structured Multi-Sheet Tables & KPI Dict
    XL->>XL: Apply Styles, Formulas, Column Widths & Conditional Rules
    XL-->>View: In-Memory / Temp .xlsx Workbook
    View->>SQL: Record Entry in import_export_logs
    View-->>User: Download Formatted .xlsx File
```

---

## 14. Testing Requirements

Testing will be formally executed during **Phase 4: Testing and Integration**. All test suites listed below are currently **Planned**.

### 14.1 Testing Strategy & Levels

| Test Level | Focus Area | Planned Approach / Tooling |
| :--- | :--- | :--- |
| **Unit Testing** | Model methods, completion percentage math, quiz scoring, weighted grades, Pandas cleaning rules, NumPy statistical functions. | Django `TestCase` / `pytest` |
| **Integration Testing** | Django ↔ MySQL persistence, transactions, foreign key rules, SQL queries matching ORM records, Pandas → OpenPyXL pipeline. | Test database with fixture datasets |
| **Functional / E2E Testing** | Complete Admin, Instructor, and Student user journeys from login to course completion and report download. | Manual & automated Django client tests |
| **Security & RBAC Testing** | Role boundary enforcement, unauthorized URL access (`403`), CSRF protection, SQL injection probes, XSS escaping, file upload validation. | Negative security test cases |
| **Excel & Data Validation** | Corrupted files, missing columns, invalid emails, duplicate rows, formula correctness, formatting integrity in `.xlsx` output. | Automated assertions + manual Excel/LibreOffice inspection |
| **Performance & Usability** | Page load timing with realistic synthetic dataset, pagination behavior, responsive layout checks across browsers. | Local timing checks & browser review |
| **User Acceptance Testing (UAT)** | Scenario walkthrough with mentor/evaluator verifying every `Must Have` requirement meets expectations. | Structured UAT checklist |

### 14.2 Representative Test Case Matrix (All Planned)

| Test ID | Module | Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| `TC-01` | Accounts | Student registers with duplicate email | Form rejects submission with clear validation error; no duplicate record created. | Planned |
| `TC-02` | Accounts / RBAC | Student requests Admin dashboard URL or another student's grade page | Access denied (`403 Forbidden` or safe redirect); zero data leaked. | Planned |
| `TC-03` | Courses | Instructor attempts to edit a course owned by another instructor | Access denied (`403 Forbidden`). | Planned |
| `TC-04` | Courses | Create course, add 2 modules and 5 lessons, publish course | Course appears in public catalog with exact module/lesson ordering. | Planned |
| `TC-05` | Enrollments | Student enrolls in published course, then attempts duplicate enrollment | First enrollment succeeds; duplicate blocked gracefully by constraint/validation. | Planned |
| `TC-06` | Progress | Student completes 3 of 5 published lessons | Progress displays `60.0%` accurately and persists in MySQL. | Planned |
| `TC-07` | Assessments | Student submits quiz with known correct/incorrect answers | Auto-graded score and pass/fail status match exact expected points. | Planned |
| `TC-08` | Assessments | Student exceeds quiz `max_attempts` | New attempt prevented with clear message. | Planned |
| `TC-09` | Assessments | Student uploads disallowed file extension (e.g., `.exe`) for assignment | Upload rejected cleanly with allowed-type guidance. | Planned |
| `TC-10` | Assessments | Instructor grades submission with marks > `max_marks` | Validation error prevents saving out-of-range marks. | Planned |
| `TC-11` | Analytics (SQL) | Compare SQL enrollment/completion aggregates with direct seed-data counts | 100% numeric match across categories and courses. | Planned |
| `TC-12` | Analytics (NumPy/Pandas) | Pass known score array `[40, 60, 70, 80, 100]` to stats service | Mean = `70.0`, Median = `70.0`, Pass Rate (≥50) = `80.0%`, exact `std` and quartiles verified. | Planned |
| `TC-13` | Excel Import | Upload `.xlsx` with 10 valid rows + 3 invalid rows (bad email, missing role, duplicate) | Valid rows handled per policy; 3 invalid rows clearly flagged with exact row numbers and reasons; logged in `import_export_logs`. | Planned |
| `TC-14` | Excel Export | Export Course Gradebook `.xlsx` and open in spreadsheet viewer | Workbook opens cleanly; contains Summary + Gradebook sheets, styled headers, formulas, percentages, and accurate data. | Planned |
| `TC-15` | Security | Submit SQL injection string (`' OR 1=1 --`) in catalog search / filter | Treated strictly as literal text; parameterized query returns safe empty/matching results. | Planned |
| `TC-16` | Audit Logging | Admin deactivates user and changes another user's role | Both events recorded immutably in `audit_logs` with actor and timestamp. | Planned |

### 14.3 Entry and Exit Criteria for Testing

- **Entry Criteria (Start of Phase 4):** All `Must Have` modules implemented, MySQL migrations applied cleanly, seed dataset loaded, code committed to Git.
- **Exit Criteria (Completion of Phase 4):** 100% of `Must Have` test cases executed; all critical/high-severity defects fixed and re-tested; analytics and Excel outputs verified against baseline calculations; test summary report prepared for Phase 5.

---

## 15. Expected Outcomes

Upon successful completion of all five development phases, the project is expected to deliver:

### 15.1 Functional Deliverables

- A fully working, role-based **Django + MySQL E-Learning LMS** web application supporting Admin, Instructor, and Student workflows.
- Complete course lifecycle management (`Category → Course → Module → Lesson`), enrollment, progress tracking, quizzes, assignments, grading, and announcements.

### 15.2 Data, SQL & Excel Deliverables

- Normalized **MySQL 3NF database schema** with ER diagram, DDL scripts, constraints, indexes, and synthetic seed data.
- Reusable library of **SQL reporting queries / views**.
- Integrated **Pandas & NumPy analytics engine** powering dashboards and statistical insights.
- Production-quality **Pandas & OpenPyXL Excel module** offering validated bulk-import templates and styled, formula-enabled `.xlsx` reports.

### 15.3 Documentation & Submission Deliverables

- `documentation/PRD.md` (this baseline requirements specification — Phase 1).
- Phase 2 Database Design & Data Dictionary documentation.
- Phase 4 Test Plan & Execution Report.
- Phase 5 `README.md` with clear installation/setup guide, user manual, screenshots, and final internship submission report hosted cleanly on **GitHub**.

---

## 16. Future Enhancements

The following capabilities are **Deferred / Future** enhancements outside the current internship release:

| Enhancement | Description | Estimated Value |
| :--- | :--- | :--- |
| **Digital Certificates & Badges** | Auto-generated PDF completion certificates with unique verification IDs/QR codes upon reaching 100% completion and passing score. | High |
| **Discussion Forums & Q&A** | Threaded course-level discussions between students and instructors for peer learning. | High |
| **Email & SMS Notifications** | Automated SMTP/provider-backed email digests for enrollments, due-date reminders, and graded submissions. | High |
| **REST API & Mobile App** | Django REST Framework (DRF) API enabling native Android/iOS apps or third-party integrations. | High |
| **Payment Gateway Integration** | Paid courses, coupons, invoicing, and checkout flows (e.g., Stripe/Razorpay). | Medium |
| **Live Classes & Video Hosting** | Integration with Zoom/Google Meet APIs or adaptive cloud video streaming (e.g., S3 + HLS). | Medium |
| **Adaptive / AI Recommendations** | Course recommendations and weak-topic identification using historical Pandas/NumPy/ML models. | Medium |
| **Cloud Storage & Production Deployment** | Containerization (Docker), PostgreSQL/managed MySQL, cloud object storage for media files, HTTPS, CI/CD pipelines. | Medium |
| **SCORM / LTI / xAPI Support** | Compatibility with external enterprise authoring tools and institutional identity providers (SSO/OAuth2). | Low–Medium |
| **Advanced Proctoring & Question Banks** | Randomized question pools, question tagging, and richer essay/code-grading workflows. | Low–Medium |

---

## 17. Risks, Dependencies, and Mitigations

| Risk / Dependency | Likelihood | Impact | Mitigation Strategy |
| :--- | :---: | :---: | :--- |
| **Scope Creep** | Medium | High | Strictly prioritize `Must Have` features per this PRD; defer non-essential items to Section 16. |
| **MySQL Environment / Driver Setup Issues** | Medium | Medium | Document exact MySQL & driver setup steps in Phase 2; verify connection early before building apps. |
| **Messy Bulk Excel Uploads** | High | Medium | Provide strict OpenPyXL templates, validate types/required fields in Pandas, wrap writes in atomic transactions, and report row-level errors. |
| **Analytics Mismatch vs. Raw Data** | Medium | Medium | Cross-validate Pandas/NumPy KPI outputs against independent SQL aggregations and small hand-computed unit tests. |
| **Accidental Secret Exposure on GitHub** | Low | High | Create `.gitignore` before the first commit; keep credentials strictly in `.env` and share only `.env.example`. |
| **Incomplete Testing Before Submission** | Medium | High | Reserve dedicated Phase 4 time for systematic test execution and defect fixing prior to Phase 5 documentation. |

---

## 18. Revision History and Approval

### 18.1 Revision History

| Version | Date | Author | Summary of Changes | Phase |
| :---: | :--- | :--- | :--- | :---: |
| **1.0** | 2026-12-22 | Intern / Project Owner | Initial complete Product Requirements Document covering all required sections, roles, SQL/Pandas/NumPy/OpenPyXL specifications, 5-phase roadmap, database design plan, workflows, and testing requirements. | Phase 1: Requirement Analysis |

### 18.2 Phase 1 Review Sign-Off (Pending)

| Role | Name | Signature / Approval | Date |
| :--- | :--- | :--- | :--- |
| **Intern / Developer** | *To be filled* | *Pending* | *Pending* |
| **Internship Mentor / Reviewer** | *To be filled* | *Pending* | *Pending* |

---

*End of Product Requirements Document (v1.0) — All software features, database objects, analytics pipelines, Excel utilities, and tests described herein are **Planned** and awaiting subsequent development phases.*
