# Lumina LMS — Windows Installation & Setup Guide

This beginner-friendly guide covers both **running an existing installation** and **setting up Lumina LMS from scratch on Windows 10/11**.

> **Safety Notice:** Never commit your `.env` file or share real passwords. Never run destructive database reset commands (`DROP DATABASE`, `TRUNCATE`, etc.) against a database containing real data.

---

## 1. Required Software

| Software | Version Used in This Project | Purpose |
| :--- | :--- | :--- |
| **Python** | `3.11.9` | Backend runtime |
| **MySQL Server** | `26.10` | Relational database server |
| **Git** | Latest | Version control |
| **Web Browser** | Chrome / Edge / Firefox | Accessing Lumina LMS |

---

## 2. Quick Start — Existing Local Installation

If the virtual environment (`venv`), `.env`, and MySQL database `elearning_lms` are already configured:

1. Ensure the **MySQL Windows service** is running (`Services` app → check `MySQL` service is *Running*).
2. Open PowerShell in the project folder:
   ```powershell
   cd C:\Users\HP\Documents\E-Learning-LMS
   ```
3. Verify Django configuration:
   ```powershell
   .\venv\Scripts\python.exe manage.py check
   ```
4. Start the development server:
   ```powershell
   .\venv\Scripts\python.exe manage.py runserver
   ```
5. Open your browser at:
   - **Public Home:** http://127.0.0.1:8000/
   - **Course Catalog:** http://127.0.0.1:8000/courses/
   - **Sign In:** http://127.0.0.1:8000/accounts/login/
   - **Django Admin:** http://127.0.0.1:8000/admin/

*(Do **not** overwrite your existing `.env` file.)*

---

## 3. First-Time Setup (Fresh Windows Machine)

### Step 1: Clone or Open the Repository
```powershell
git clone <your-repository-url>
cd E-Learning-LMS
```

### Step 2: Create and Activate a Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, you can run commands directly via `.\venv\Scripts\python.exe` without activating.)*

### Step 3: Install Required Python Packages
```powershell
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install Django==5.2.20 mysqlclient==2.3.2 python-dotenv==1.2.4 pandas==3.1.2 numpy==2.4.6 openpyxl==3.1.5
```

### Step 4: Create the MySQL Database & Dedicated User
Connect to MySQL using your root account in MySQL Command Line Client (you will be prompted for your root password securely — do not paste it into scripts or files):
```sql
CREATE DATABASE elearning_lms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'lms_user'@'localhost' IDENTIFIED BY '<YOUR_STRONG_PASSWORD>';
GRANT ALL PRIVILEGES ON elearning_lms.* TO 'lms_user'@'localhost';
FLUSH PRIVILEGES;
```

### Step 5: Create Your Local `.env` File
Copy `.env.example` to `.env` (only if `.env` does **not** already exist):
```powershell
Copy-Item .env.example .env
```
Open `.env` in a text editor and replace the placeholder values with a secure Django `SECRET_KEY` and your MySQL password from Step 4:
```env
SECRET_KEY=<YOUR_SECURE_DJANGO_SECRET_KEY>
# Use DEBUG=True for local development only. Set DEBUG=False in production!
DEBUG=True

DB_ENGINE=django.db.backends.mysql
DB_NAME=elearning_lms
DB_USER=lms_user
DB_PASSWORD=<YOUR_STRONG_PASSWORD>
DB_HOST=localhost
DB_PORT=3306
```
To generate a strong `SECRET_KEY` locally:
```powershell
.\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Confirm `.env` is ignored by Git (already included in `.gitignore`). Never commit `.env` to GitHub, and always set `DEBUG=False` for production deployments.

### Step 6: Apply Django Migrations
```powershell
.\venv\Scripts\python.exe manage.py migrate
```
This creates all 24 tables (`accounts.User` maps to `users`, plus all LMS & Django tables).

### Step 7: Create an Admin / Superuser Account
```powershell
.\venv\Scripts\python.exe manage.py createsuperuser
```
Enter a username, unique email address, and strong password. Then set `role = 'ADMIN'` via Django Admin (`/admin/` → Users) so the account can access `/admin-portal/` as well as `/admin/`.

### Step 8: Run System Check & Start Server
```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py runserver
```

---

## 4. Key Application URLs

| Area | URL |
| :--- | :--- |
| Public Home / About / Contact | `/`, `/about/`, `/contact/` |
| Course Catalog / Details | `/courses/`, `/courses/<slug>/` |
| Login / Register / Forgot Password | `/accounts/login/`, `/accounts/register/`, `/accounts/forgot-password/` |
| Profile / Change Password | `/accounts/profile/`, `/accounts/password/change/` |
| Student Portal | `/student/dashboard/`, `/student/courses/`, `/student/quizzes/`, `/student/assignments/` |
| Instructor Studio | `/instructor/dashboard/`, `/instructor/courses/`, `/instructor/students/`, `/instructor/quizzes/`, `/instructor/assignments/`, `/instructor/submissions/` |
| Custom Admin Console | `/admin-portal/`, `/admin-portal/users/`, `/admin-portal/categories/`, `/admin-portal/courses/`, `/admin-portal/enrollments/` |
| Analytics & Excel Reports | `/admin-portal/analytics/`, `/admin-portal/reports/` |
| Django Admin Fallback | `/admin/` |

---

## 5. Running the Automated Test Suite (Isolated SQLite)

Because `lms_user` is least-privileged and scoped only to `elearning_lms.*` (without `CREATE DATABASE`), run the automated test suite against an isolated in-memory SQLite database so MySQL remains untouched:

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

## 6. Troubleshooting Common Issues

| Issue | Likely Cause | Fix |
| :--- | :--- | :--- |
| `ERROR 1045: Access denied for user 'lms_user'@'localhost'` | Password mismatch in `.env` or user missing | Confirm `DB_PASSWORD` in `.env` matches the MySQL password for `lms_user@localhost`. |
| `Can't connect to MySQL server on 'localhost:3306'` | MySQL Windows service is stopped | Start the MySQL service in Windows `services.msc`. |
| `mysqlclient` install fails | Missing build wheel on Python version | Ensure Python 3.11 (64-bit) is used and upgrade `pip` first. |
| `Access Denied (403)` on `/admin-portal/` | Logged-in user does not have `role='ADMIN'` | Update the user's `role` to `ADMIN` via Django `/admin/`. |
| Empty catalog / dashboards | Database has no courses/enrollments yet | Log in as Admin/Instructor to create a Category and publish a Course. |
| Static CSS/JS missing | Server started from wrong folder | Run `manage.py runserver` from the project root (`E-Learning-LMS`). |
