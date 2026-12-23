# Lumina LMS — User Manual

Welcome to **Lumina LMS**. This guide walks **Students**, **Instructors**, and **Administrators** step by step through every implemented feature using the live application routes.

---

## 1. Student Guide

### 1.1 Registering & Signing In
1. Visit **Register** (`/accounts/register/`).
2. Enter your **Full Name**, **Email Address**, **Password**, and **Confirm Password**.
   *(Public registration always creates a `STUDENT` account.)*
3. Visit **Sign In** (`/accounts/login/`), enter your email and password, optionally check **Remember me for 14 days**, and click **Sign In**. You are redirected to your **Student Dashboard** (`/student/dashboard/`).
4. Use **My Profile** (`/accounts/profile/`) to update your name, phone number, picture URL/path, bio, or date of birth. Use **Security** (`/accounts/password/change/`) to change your password securely.

### 1.2 Browsing & Enrolling in Courses
1. Open **Course Catalog** (`/courses/`). Use the search box, category pills, and level filter to find published courses.
2. Click a course card to open **Course Details** (`/courses/<slug>/`) showing curriculum modules, lessons, and instructor bio.
3. Click **Enroll Now** (`POST /courses/<slug>/enroll/`). Duplicate enrollments are automatically prevented.

### 1.3 Learning & Tracking Progress
1. View all enrolled courses under **My Courses** (`/student/courses/`), with search and status filters (*Active*, *Completed*).
2. Click **Continue Learning** or **Start Course** to open the **Lesson Player** (`/student/courses/<slug>/learn/`).
3. Move through lessons using the sidebar outline or **Previous / Next** buttons.
4. Click **Mark as Complete** to toggle completion. Your course progress percentage updates immediately (reaching `100%` automatically marks the course **Completed**).

### 1.4 Taking Quizzes & Viewing Results
1. Open **My Quizzes** (`/student/quizzes/`) to see published quizzes in your enrolled courses.
2. Click **View Instructions** (`/student/quizzes/<id>/`) to review question count, pass threshold, attempts remaining, and time limit.
3. Click **Start Quiz** to launch the interactive single-choice MCQ runner (`/student/attempts/<attempt_id>/`).
4. Use the question navigator pills or **Previous / Next** to move between questions. If the quiz has a time limit, the countdown timer displays the server-calculated remaining time. *(Note: refreshing the page never resets or extends your deadline, and late answers submitted after the deadline are rejected by the server.)*
5. Click **Submit Quiz** and confirm in the dialog. Your quiz is graded automatically and you are redirected to **Quiz Results** (`/student/attempts/<attempt_id>/result/`) showing your score, pass/fail status, and answer review.

### 1.5 Submitting Assignments & Checking Grades
1. Open **Assignments** (`/student/assignments/`) and filter by *Pending*, *Submitted*, *Graded*, or *Overdue*.
2. Click an assignment to read instructions and due date (`/student/assignments/<id>/`).
3. Enter your written response and/or optional reference link or file path *(direct binary file uploads are deferred)*, then click **Submit Assignment**.
4. Once graded by your instructor, return to the assignment page to view your marks, status, and written feedback.

---

## 2. Instructor Guide

### 2.1 Accessing Instructor Studio
Sign in with an `INSTRUCTOR` account (`/accounts/login/`) to land on **Instructor Studio** (`/instructor/dashboard/`). The dashboard displays live counts for courses, enrolled students, pending grading, average performance, a progress bar chart, recent activity, and pending submissions.

### 2.2 Creating & Publishing Courses
1. Click **Create Course** (`/instructor/courses/new/`).
2. Select a **Category**, enter **Course Code**, **Title**, optional **Slug**, **Description**, **Level**, **Status** (*Draft* or *Published*), **Duration**, and optional thumbnail path. Ownership is assigned automatically to your account.
3. From **Manage Course** (`/instructor/courses/<id>/`), click **Publish Course** or **Move to Draft** anytime. Draft courses are hidden from the public catalog.

### 2.3 Managing Modules & Lessons
1. On **Manage Course**, click **Add Module** (`/instructor/courses/<course_id>/modules/new/`).
2. Use the **Up / Down arrows** to reorder modules safely without conflicts.
3. Click **+ Lesson** inside any module (`/instructor/modules/<module_id>/lessons/new/`). Choose `TEXT` (requires body content), `VIDEO_LINK` (requires video URL), or `DOCUMENT` (requires attachment path).
4. Use **Hide / Publish**, **Edit**, **Up / Down**, or **Delete** as needed. *(Items referenced by student progress records cannot be deleted.)*

### 2.4 Managing Quizzes & Single-Choice MCQs
1. Open **Quizzes** (`/instructor/quizzes/`) and click **Create Quiz** (`/instructor/quizzes/new/`). Configure pass score, max attempts, optional time limit (minutes), availability window, and publish status.
2. On the quiz detail page (`/instructor/quizzes/<id>/`), click **Add MCQ Question** to enter the prompt, points, order, 2–4 answer options, and select the single correct answer.
3. Correct answers are visible only to you (and admins) and never shown to students before submission.

### 2.5 Managing Assignments & Grading Submissions
1. Open **Assignments** (`/instructor/assignments/`) to create, edit, or publish/unpublish coursework.
2. Open **Grading Queue** (`/instructor/submissions/`) and filter by course or status (*Submitted*, *Graded*, *Resubmission Requested*).
3. Click **Grade** (`/instructor/submissions/<id>/grade/`), review the student's response and reference link (and *Late* badge if submitted after due date), enter marks (`0` to max marks), pick a status, write feedback, and click **Save Grade & Feedback**.

### 2.6 Monitoring Students
Open **Students** (`/instructor/students/`) to view enrolled students strictly within your own courses. Filter by course, status, or search text, and click **View** to inspect lesson completions, quiz attempts, and assignment submissions.

---

## 3. Administrator Guide

### 3.1 Accessing Admin Console
Sign in with an `ADMIN` account to land on **Admin Console** (`/admin-portal/`). Django's built-in `/admin/` remains available from the sidebar for staff/superusers.

### 3.2 Managing Users & Roles
1. Open **Users** (`/admin-portal/users/`). Search or filter by role (*Student*, *Instructor*, *Admin*) or account status (*Active*, *Inactive*).
2. Click **View** or **Edit** to update name, email, role, or activation status.
3. Safeguards automatically prevent deactivating/demoting your own account or removing the last active `ADMIN`.

### 3.3 Managing Categories, Courses & Enrollments
- **Categories** (`/admin-portal/categories/`): Create, edit, and safely delete unused categories. Categories assigned to existing courses are protected from deletion.
- **Courses** (`/admin-portal/courses/`): Inspect all courses across instructors, filter by category/status, review modules/lessons/enrollments, and publish/unpublish courses.
- **Enrollments** (`/admin-portal/enrollments/`): Search and inspect student-course enrollments, progress bars, quiz attempts, and submissions.

### 3.4 Assessment Oversight
Use **Quizzes** (`/admin-portal/assessments/quizzes/`), **Assignments** (`/admin-portal/assessments/assignments/`), and **Submissions** (`/admin-portal/assessments/submissions/`) to monitor assessment volume, pass rates, and grading status platform-wide.

### 3.5 Analytics & Excel Reports
1. Open **Analytics** (`/admin-portal/analytics/`) to explore Pandas/NumPy KPIs, monthly enrollment trends, most/least enrolled courses, student statistics, and instructor summaries. Apply optional filters (*Start Date*, *End Date*, *Course*, *Instructor*, *Assessment Type*).
2. Open **Excel Reports** (`/admin-portal/reports/`), apply any desired filters, and click **Download .xlsx** on any of the 5 reports:
   - *Platform Overview Report*
   - *Student Performance Report*
   - *Course Performance Report*
   - *Instructor Performance Report*
   - *Assessment Report*
3. Workbooks stream directly to your browser with styled headers, frozen panes, auto-filters, and formula-injection protection.
