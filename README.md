# SCHONO

SCHONO (Smart Scholarship Finder Platform) is a Django-based web application that helps students discover scholarships, evaluate rule-based eligibility, manage scholarship documents, and track scholarship applications from a single student portal.

This README is the **common project README** intended to be kept identical across the project branches:
main, rontend-development, ackend-development, database, and i-development.

> **Status note (verified from code):** The repository currently contains implemented Frontend, Django Backend, SQLite/ORM Database, and Supabase document-storage workflows. The "AI Recommendations" page is a **frontend demo/placeholder** (simulated ranking data). There is **no trained ML/AI recommendation model or inference pipeline** in this codebase yet.

---

## 1. Project Overview

SCHONO provides:
- A public landing page and scholarship browsing experience.
- Student registration/login and a protected student portal.
- Student profile capture (personal, academic, financial, and eligibility-related details).
- Secure scholarship certificate/document upload and manual admin verification.
- Rule-based scholarship eligibility checking against the saved student profile.
- Scholarship search/filtering, save/unsave, and application tracking.
- A dashboard that summarizes profile completion, documents, eligibility, saved scholarships, and applications.

The project is built as a server-rendered Django application using Django templates, static CSS/JS, Django ORM models, and Supabase Storage for private document files.

## 2. Problem Statement

Students often miss relevant scholarship opportunities because scholarship information is scattered, eligibility rules are hard to compare manually, and document/application tracking is fragmented. SCHONO addresses this by centralizing scholarship listings, student profile data, document verification status, and application tracking in one platform.

## 3. Objectives and Features

### Objectives
- Make scholarship discovery easier through searchable listings.
- Help students understand eligibility using transparent rule-based checks.
- Collect and maintain student profile data required for eligibility evaluation.
- Support secure document submission and manual verification before scholarship progression.
- Provide a foundation for future AI/ML-based recommendation features.

### Feature status

| Feature | Status | Notes |
|---|---|---|
| Public home/landing page | Completed | Django template + static frontend assets. |
| Student signup/login/logout | Completed | Django auth with custom forms/views; email used as login identifier. |
| Password reset flow | Completed | Django built-in password reset views with SCHONO templates. |
| Student profile/details form | Completed | Multi-step details page + profile edit page; data stored in StudentProfile. |
| Profile completion indicator | Completed | Calculated from profile fields (profile_completion_percent). |
| Document upload (PDF/JPG/PNG) | Completed | Uploaded to private Supabase bucket; metadata stored in Django DB. |
| Manual admin document review | Completed | Staff review view + Django Admin review/actions; rejection requires remarks. |
| Signed URL document access | Completed | Server-side signed URL generation; owner/staff-only access. |
| Dashboard gate on required approved docs | Completed | Students must have all required documents approved before dashboard access (staff/superuser exempt). |
| Scholarship listing/search/filter | Completed | DB-backed active scholarships with pagination and filters. |
| Scholarship detail page | Completed | Shows scholarship data and rule-based eligibility result for logged-in students. |
| Rule-based eligibility checking | Completed | Deterministic checks in scholarships.services.check_eligibility (not AI/ML). |
| Save/unsave scholarships | Completed | Authenticated user feature with uniqueness constraint. |
| Application tracking | Completed | Student can create/update tracking status per scholarship. |
| Notifications & tracking page | Partially implemented | Tracking tab renders real application records; notifications model/UI plumbing is placeholder/minimal (no real notification generation flow). |
| AI/ML recommendations | Planned / demo placeholder | ecommendations page exists but uses simulated/static frontend data; no ML model, training, or inference code. |
| Production deployment config (Docker/Procfile/CI) | Planned | No deployment manifests in repository; local Django runserver workflow is documented. |

## 4. Complete Technology Stack

### Frontend
- HTML5 (Django templates)
- CSS3 (custom styles in static/css/)
- JavaScript (vanilla JS in static/js/)
- Bootstrap 5 (CDN)
- Bootstrap Icons (CDN)
- Google Fonts (Poppins)

### Backend
- Python
- Django 5.2.x (project currently uses Django 5.2; equirements.txt: Django>=5.1,<6.0)
- Django ORM
- Django Authentication (django.contrib.auth)
- Django Admin
- Django Messages framework
- python-dotenv for local .env loading

### Database
- SQLite (default/local development database: db.sqlite3)
- Django migrations for schema management

### Storage / External Services
- Supabase Storage (private bucket for document files)
- supabase Python client (server-side only)

### Testing
- Django TestCase / unittest.mock

## 5. System Architecture

SCHONO follows a Django monolith (server-rendered MVC/MVT style):

1. **Browser (Frontend UI)**  
   User interacts with Django-rendered templates styled by static CSS/JS.
2. **Django URL routing (schono_project/urls.py)**  
   Routes requests to app views.
3. **Backend views/forms/services**  
   Validate input, enforce access rules, execute business logic (profile save, eligibility checks, tracking, document review).
4. **Database (SQLite via Django ORM)**  
   Stores users/profiles/scholarships/documents/saved records/applications.
5. **Supabase Storage (private bucket)**  
   Stores uploaded certificate files. Django stores only metadata and verification state; file access is via short-lived signed URLs generated server-side.

### High-level flow
- Student registers/logs in.
- Student completes profile and uploads required documents.
- Admin/staff manually reviews documents (Approve/Reject with remarks).
- After required documents are approved, student can access dashboard.
- Student searches scholarships, views rule-based eligibility, saves scholarships, and tracks applications.

## 6. Frontend Development

**Responsibility:** User interface, page layout, styling, client-side interaction, and template rendering.

### Implemented frontend areas
- Templates in 	emplates/ (pages, partials, registration/password reset templates).
- Static assets in static/css/, static/js/, and static/images/.
- Shared base layout and navigation (	emplates/base.html, 	emplates/partials/*).
- Responsive UI using Bootstrap + project custom styles.

### Main UI pages
- Home (home.html)
- Login/Signup (login.html)
- Student details / document upload (student_details.html)
- Dashboard (dashboard.html)
- Profile (profile.html)
- Scholarship search (scholarship_search.html)
- Scholarship details (scholarship_details.html)
- Saved scholarships (saved_scholarships.html)
- Notifications & application tracking (
otifications_tracking.html)
- Recommendations (demo/placeholder UI) (ecommendations.html)

### Frontend notes
- The recommendations UI currently displays **simulated match data** (explicitly labeled in template) and is not connected to a live AI/ML backend.
- Protected portal pages require authentication.

## 7. Backend Development (Python, Django)

**Responsibility:** Business logic, authentication, authorization, validation, routing, data access, document workflow, and admin operations.

### Django project/apps
- schono_project/ - project settings, root URLs, base page views
- ccounts/ - registration/login/logout/password reset views and forms
- students/ - student profile model/forms/services/views
- documents/ - upload, metadata, signed URL access, manual review workflow
- scholarships/ - scholarship model, search/filter, detail, save/unsave views, rule-based eligibility service
- saved_scholarships/ - saved scholarship model/admin/view
- pplications/ - application tracking model/form/view
- 
otifications/ - placeholder app/model (no real notification workflow implemented)
- eligibility/ - placeholder app (actual eligibility logic currently lives in scholarships/services.py)
- core/ - base app scaffold

### Implemented backend behaviors
- Email-based registration/login (username normalized to email).
- Atomic registration (user + student profile creation).
- Profile create/update with validation.
- Scholarship filtering (query/category/education/state/amount/deadline).
- Rule-based eligibility evaluation with human-readable reasons.
- Document upload validation (type/size/MIME/extension checks).
- Transaction-safe document metadata replacement and cleanup handling.
- Manual admin review endpoints and Django Admin actions.
- Dashboard access gating based on required approved documents.

## 8. Database Development (Actual Database and Models)

**Responsibility:** Data modeling, relationships, constraints, migrations, indexing, and query integrity/performance.

### Actual database
- **SQLite** is the configured default database (schono_project/settings.py, db.sqlite3 for local dev).
- No PostgreSQL migration is configured in this codebase.

### Main models (actual)
- students.StudentProfile (OneToOne with uth.User)
  - Personal/academic/financial/additional fields
  - Validators and DB check constraints for ranges/non-negative values
  - Legacy cgpa_percentage field retained
- scholarships.Scholarship
  - Scholarship metadata, eligibility criteria fields, deadline/URL fields
  - Range/date check constraints and performance indexes
- documents.Document
  - Metadata only (no file binary in DB): owner/profile, type, storage path, filename, MIME, size, verification status, remarks, reviewer/timestamps
  - Unique constraint: one document per (student_profile, document_type)
  - Check constraint: non-negative file size
  - Index for profile + verification status
- saved_scholarships.SavedScholarship
  - Links uth.User and Scholarship
  - Unique constraint prevents duplicate saves
  - Index for student + saved date
- pplications.Application
  - Links StudentProfile and Scholarship
  - Tracks status/reference/remarks/dates
  - Unique constraint per student profile + scholarship
  - Indexes for status/updated-at lookups
- 
otifications.Notification
  - Placeholder model file only (no implemented fields/workflow)

### Database practices implemented
- Django migrations tracked per app.
- DB-level check constraints for numeric/date integrity (Phase 6 Stage 2).
- Targeted indexes for common query patterns (Phase 6 Stage 3).
- Transaction safety for registration and document metadata replacement flow (Phase 6 Stage 4).
- Admin queryset optimization via list_select_related where relevant.

## 9. AI Development (Actual Implementation and Planned Features)

**Responsibility (intended):** Future intelligent recommendation/ranking of scholarships based on student profile and behavior.

### Actual implementation (current code)
- **No AI/ML model is implemented in this repository.**
- No model training scripts, datasets, feature pipelines, or inference services are present.
- The /recommendations/ page is a protected template page labeled as a demo (Simulated Match Data (No Live AI/ML)).

### What exists today (not AI)
- **Rule-based eligibility checking** is implemented in scholarships/services.py.
- It uses deterministic comparisons (education level, course/department/year, percentage/CGPA, income, community, school background, state, deadlines/criteria presence).
- It returns transparent statuses: Eligible, Not Eligible, or Additional Information Required with reasons.

### Planned AI features (not implemented)
- Profile-aware scholarship recommendation ranking (ML/AI model).
- Personalized explanation/scoring model beyond deterministic rules.
- Recommendation feedback loop / learning from user actions.
- Notification intelligence (deadline/reminder prioritization) if added later.

## 10. Supabase Storage and Document Verification

### Storage design
- Document files are stored in a **private** Supabase Storage bucket (default: student-documents).
- Django stores only document metadata in the documents.Document table.
- Supabase secret key is used **server-side only** (never exposed to frontend).

### Upload and validation rules
- Allowed file types: PDF, JPG/JPEG, PNG
- Max upload size: 5 MB by default (SCHONO_MAX_UPLOAD_MB configurable)
- Validation checks extension, size, MIME type, and extension/MIME consistency.
- Uploads require Supabase configuration; missing config returns a user-safe error.

### Verification workflow (manual)
- Uploaded/replaced document status is set to Pending.
- Staff/admin reviews documents manually.
- Statuses: Pending, Approved, Rejected.
- Rejection requires admin remarks.
- Bulk admin rejection is blocked (to prevent bypassing remarks / partial unsafe updates); reject individually with remarks.
- Students can replace rejected/pending documents; replacement resets verification status to Pending and clears prior review fields.

### Access control
- Students can access only their own document records/signed URLs.
- Staff/superusers can access/review documents.
- Signed URLs are generated server-side and expire (default 300 seconds).

## 11. Authentication and Security

### Implemented
- Django authentication (session-based) for login/logout.
- Protected student portal pages using login-required checks/mixins.
- CSRF protection via Django middleware/templates.
- Password validation using Django password validators.
- Password reset flow using Django built-in views.
- Server-side form validation for profile, document upload, scholarship filters, and application tracking.
- Safe redirect handling for save/unsave actions (url_has_allowed_host_and_scheme).
- Secrets loaded from environment variables (.env locally); .env is gitignored.

### Important security notes
- Do **not** commit .env or real credentials.
- Do **not** expose SUPABASE_SECRET_KEY to frontend/client code.
- SQLite is for local development; production deployment should use hardened settings and a production-ready DB configuration.
- DEBUG/hosts/secret key must be set appropriately for deployment.

## 12. Project Folder Structure

`	ext
SCHONO/
|-- manage.py
|-- requirements.txt
|-- README.md
|-- .env.example
|-- .gitignore
|-- db.sqlite3                    # local development DB (not for sharing)
|-- schono_project/               # Django project config (settings, root urls, base views)
|-- accounts/                     # auth forms/views/tests
|-- students/                     # profile model/forms/views/services/tests
|-- documents/                    # upload/storage/review models, services, views, admin, tests
|-- scholarships/                 # scholarship model, search/detail views, rule-based eligibility
|-- saved_scholarships/           # saved scholarship model/views/admin
|-- applications/                 # application tracking model/forms/views/admin
|-- notifications/                # placeholder app (minimal)
|-- eligibility/                  # placeholder app (logic currently in scholarships/services.py)
|-- core/                         # scaffold app
|-- templates/                    # Django templates (pages + partials + registration)
|-- static/                       # CSS/JS/images
-- */migrations/                 # Django migrations per app
`

## 13. Installation and Setup

### Prerequisites
- Python 3.11+ recommended (project tested locally with Python/Django 5.2 environment)
- pip
- A Supabase project (only required for document upload/review storage features)

### Local setup (Windows PowerShell)
1. Clone/open the project and go to the project root.
2. Create and activate a virtual environment:
   `powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   `
3. Install dependencies:
   `powershell
   pip install -r requirements.txt
   `
4. Create a local .env file from .env.example and fill values (keep it private).
5. Apply migrations:
   `powershell
   python manage.py migrate
   `
6. (Optional) Create an admin/staff user for document review:
   `powershell
   python manage.py createsuperuser
   `
7. Run the development server:
   `powershell
   python manage.py runserver
   `
8. Open http://127.0.0.1:8000/.

### Notes
- If Supabase variables are missing, core pages still work, but document upload/signed URL actions will show configuration errors.
- The SQLite DB file (db.sqlite3) is local development data and should not be committed/shared as project data.

## 14. Environment Variables

Create a local .env in the project root (see .env.example). **Never commit real secrets.**

| Variable | Required | Purpose | Example / Placeholder |
|---|---|---|---|
| DJANGO_SECRET_KEY | Recommended | Django secret key | change-me-in-production |
| DJANGO_DEBUG | Recommended | Debug mode toggle | True (local only) |
| DJANGO_ALLOWED_HOSTS | Recommended | Allowed hosts CSV | localhost,127.0.0.1 |
| SUPABASE_URL | Required for document storage | Supabase project URL (server-side) | https://your-project-ref.supabase.co |
| SUPABASE_SECRET_KEY | Required for document storage | Supabase server-side secret key (sb_secret_...) | sb_secret_your_server_side_key |
| SUPABASE_DOCUMENTS_BUCKET | Optional | Private bucket name | student-documents |
| SUPABASE_SIGNED_URL_EXPIRES_IN | Optional | Signed URL expiry (seconds) | 300 |
| SCHONO_MAX_UPLOAD_MB | Optional | Max document upload size in MB | 5 |

## 15. Application URLs

| Path | Name | Auth | Purpose |
|---|---|---|---|
| / | home | Public | Landing page |
| /login/ | login | Public | Student login |
| /signup/ | signup | Public | Student registration |
| /logout/ | logout | POST | Logout |
| /password-reset/ | password_reset | Public | Password reset request |
| /student-details/ | student_details | Login required | Profile details + document upload (Step 5) |
| /documents/student/documents/ | documents:student_documents | Login required | Student document list |
| /documents/student/documents/upload/ | documents:student_document_upload | Login required (POST) | Upload/replace document |
| /documents/student/documents/<id>/ | documents:student_document_detail | Owner/staff | Document detail |
| /documents/student/documents/<id>/signed-url/ | documents:student_document_signed_url | Owner/staff (POST) | Generate temporary signed URL |
| /documents/staff/documents/ | documents:admin_document_review_list | Staff/superuser | Manual review queue |
| /documents/staff/documents/<id>/review/ | documents:admin_document_review | Staff/superuser | Manual review form |
| /dashboard/ | dashboard | Login + doc gate | Student dashboard |
| /profile/ | profile | Login required | Profile view/edit |
| /scholarships/ | scholarship_search | Public | Scholarship search/filter |
| /scholarships/<id>/ | scholarship_detail_by_id | Public (eligibility shown when logged in) | Scholarship details + eligibility |
| /scholarships/<id>/save/ | scholarship_save | Login required (POST) | Save scholarship |
| /scholarships/<id>/unsave/ | scholarship_unsave | Login required (POST) | Remove saved scholarship |
| /scholarships/<id>/track/ | pplication_track | Login required (POST) | Update application tracking |
| /saved-scholarships/ | saved_scholarships | Login required | Saved scholarships list |
| /notifications/ | 
otifications | Login required | Notifications/tracking page (notifications tab) |
| /application-tracking/ | pplication_tracking | Login required | Notifications/tracking page (tracking tab) |
| /recommendations/ | ecommendations | Login required | AI recommendations demo/placeholder page |
| /admin/ | Django admin | Staff/superuser | Django admin panel |

## 16. Testing

Run tests from the project root (with virtual environment activated):

`powershell
python manage.py check
python manage.py test
`

Useful targeted tests:
`powershell
python manage.py test accounts students scholarships documents --verbosity=1
`

### What is covered (examples)
- Authentication and protected route behavior
- Student profile save/update flows
- Scholarship search/filter/detail and rule-based eligibility
- Saved scholarship and application tracking flows
- Document upload validation, signed URL access control, review workflow
- Admin bulk rejection validation/atomicity
- Registration rollback and document replacement DB/storage consistency scenarios (mocked)

### Database Backup and Recovery (SQLite, Windows PowerShell)

The local database (`db.sqlite3`) is ignored by Git and is not committed. Keep database backups private and **never commit backups, `.env`, or secrets**.

Create a consistent timestamped backup (uses SQLite's online backup API; does not modify the active database):
```powershell
python manage.py backup_db
```
Backup files are written to `backups/schono_db_backup_YYYYMMDD_HHMMSS.sqlite3` (ignored by Git). Existing backups are never overwritten.

Create a backup at a custom path:
```powershell
python manage.py backup_db --output "C:\Path\To\Private\schono_backup.sqlite3"
python manage.py backup_db --output "C:\Path\To\Private\BackupFolder"
```

Verify a backup (read-only integrity check) before restoring:
```powershell
python -c "import sqlite3, sys; c = sqlite3.connect(sys.argv[1]); print(c.execute('PRAGMA quick_check').fetchone()[0]); c.close()" "C:\Path\To\Private\schono_db_backup_YYYYMMDD_HHMMSS.sqlite3"
```

Restore procedure (destructive to the active DB file — take a fresh backup first and stop the server):
1. Stop the local Django server.
2. Back up the current database:
   ```powershell
   python manage.py backup_db
   ```
3. Replace the active SQLite file with the verified backup:
   ```powershell
   Copy-Item "C:\Path\To\Private\schono_db_backup_YYYYMMDD_HHMMSS.sqlite3" "db.sqlite3" -Force
   ```
4. Confirm migration state and run checks:
   ```powershell
   python manage.py showmigrations --list
   python manage.py migrate
   python manage.py check
   ```
5. Restart the server. Document files remain in Supabase Storage; the SQLite backup contains only metadata/verification state, so coordinate restores with Supabase object state if needed.

## 17. Deployment

No production deployment manifests (Dockerfile, Procfile, CI/CD pipeline) are included in this repository at present.

### Current deployment state
- **Local development:** supported (python manage.py runserver + SQLite).
- **Production:** planned/manual. Before production deployment, configure at minimum:
  - secure DJANGO_SECRET_KEY
  - DJANGO_DEBUG=False
  - proper DJANGO_ALLOWED_HOSTS
  - HTTPS/security headers/cookie settings
  - production-grade database/storage strategy
  - static file serving strategy
  - secret management for Supabase credentials

## 18. Future Enhancements

- Implement real AI/ML recommendation engine (separate from rule-based eligibility).
- Complete notifications system (real notification records, triggers, read/unread workflow).
- Replace placeholder eligibility/core app roles or consolidate responsibilities.
- Add production deployment configuration (Docker/CI/CD/hosting).
- Add stronger audit logging and admin review history.
- Improve accessibility/performance testing and automated UI tests.
- Consider PostgreSQL for production deployments (SQLite is local-dev default).

## 19. Contributors and License

### Contributors
- SCHONO Project Team (add names/roles here)

### License
- No license file is currently included in this repository. Add a LICENSE file before public distribution.

---

## Branch Responsibility Guide (for the common README)

- **main**: stable/integration branch (project baseline).
- **rontend-development**: UI/templates/styling/client-side work.
- **ackend-development**: Django views/forms/services/auth/business logic.
- **database**: models/migrations/constraints/indexes/query and data-integrity work.
- **i-development**: future AI/ML recommendation work (currently planned; no ML implementation in this codebase snapshot).

When syncing this README across branches, keep this file identical and do **not** merge unrelated code changes between branches.
