# E-Learning Course and Learning Management System (LMS)

> **Project Status:** **Planning and Requirement Analysis Stage** (Phase 1 of 5)  
> *No Python/Django application modules, database schemas, analytics pipelines, or automated tests have been implemented yet.*

---

## Overview

The **E-Learning Course and Learning Management System (LMS)** is an internship project designed to centralize online course management, learner enrollment, structured curriculum delivery, assessments, grading, progress tracking, analytics, and automated Excel reporting inside a single role-based web platform.

Detailed requirements, architecture plans, database specifications, user workflows, and testing criteria are documented in the [Product Requirements Document (PRD)](documentation/PRD.md).

---

## Current Stage

This repository is currently in the **planning and requirement analysis stage**:

- **Completed / Created:** Baseline requirements document (`documentation/PRD.md`), repository ignore rules (`.gitignore`), and this project overview (`README.md`).
- **Not Yet Implemented:** Django project scaffold, MySQL database schema, SQL reporting scripts, Pandas/NumPy analytics services, OpenPyXL Excel import/export tools, frontend templates, and test suites.

### Official Development Phases

| Phase | Phase Name | Status |
| :---: | :--- | :---: |
| **1** | **Requirement Analysis** | In Progress |
| **2** | **Data Collection and Database Design** | Planned |
| **3** | **Development and Implementation** | Planned |
| **4** | **Testing and Integration** | Planned |
| **5** | **Documentation and Final Submission** | Planned |

---

## Planned User Roles

The LMS is planned to support strict Role-Based Access Control (RBAC) across three user roles:

- **Admin:** User and role management, category/course governance, bulk Excel imports, platform-wide analytics, formatted report exports, and audit log review.
- **Instructor:** Course, module, and lesson authoring, quiz and assignment creation, grading and feedback, course roster tracking, course analytics, and gradebook exports.
- **Student:** Course catalog discovery, enrollment, lesson consumption, progress tracking, quiz attempts, assignment submissions, grade viewing, and notifications.

---

## Planned Key Capabilities

All items listed below are **planned** for implementation in Phase 3:

- Role-based authentication, authorization, and profile management
- Structured curriculum hierarchy (`Category → Course → Module → Lesson`)
- Course enrollment management and lesson-level completion tracking
- Quizzes with automated MCQ scoring and assignments with instructor grading workflows
- Relational reporting via parameterized **SQL** queries against **MySQL**
- Data cleaning, aggregation, and statistical score analysis using **Pandas** and **NumPy**
- Pre-formatted `.xlsx` import templates, validated bulk imports, and styled multi-sheet Excel reports using **Pandas** and **OpenPyXL**
- Announcements, in-app notifications, and administrative audit logging

---

## Planned Technology Stack

| Layer / Purpose | Technology | Status |
| :--- | :--- | :---: |
| **Programming Language** | Python | Planned |
| **Web Framework** | Django | Planned |
| **Database** | MySQL | Planned |
| **Database Queries** | SQL | Planned |
| **Data Processing** | Pandas and NumPy | Planned |
| **Excel Operations** | Pandas and OpenPyXL | Planned |
| **Development Environment** | Google Antigravity | Active |
| **Version Control** | Git and GitHub | Active / Planned |

---

## Repository Structure

### Current Structure

```text
E-Learning-LMS/
├── documentation/
│   └── PRD.md          # Product Requirements Document (Phase 1 baseline)
├── .gitignore          # Python/Django ignore rules for secrets, uploads, and caches
└── README.md           # Project overview and roadmap
```

*(Application directories such as `config/`, `apps/`, `templates/`, `static/`, `sql/`, `sample_data/`, and `tests/` are planned for future phases and do not exist yet.)*

---

## Documentation

- [Product Requirements Document (`documentation/PRD.md`)](documentation/PRD.md) — Complete functional and non-functional requirements, RBAC matrix, proposed architecture, planned database schema, workflows, and test plan.

---

## Next Steps

1. Complete review and sign-off of [PRD.md](documentation/PRD.md) (Phase 1).
2. Prepare synthetic datasets, ER diagram, data dictionary, and MySQL DDL/SQL scripts (Phase 2).
3. Initialize the Django project, MySQL configuration, `requirements.txt`, and `.env.example`, then implement planned modules incrementally (Phase 3).
4. Execute unit, integration, RBAC, analytics, Excel, and acceptance testing (Phase 4).
5. Finalize setup instructions, user manual, and final submission documentation (Phase 5).
