# SCHONO

SCHONO is a scholarship discovery and eligibility checking platform.

## Current status
- Phase 1: Frontend completed.
- Phase 2: Django authentication completed.
- Phase 3: Student management completed.
- Phase 4: Document upload & manual admin verification (Supabase Storage integration).

## Tech stack
- Python / Django
- HTML, CSS, JavaScript (existing frontend preserved)
- SQLite (local development)
- Supabase Storage (private `student-documents` bucket for certificate files)

## Local setup
1. Create/activate a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a local `.env` in the project root (see `.env.example`). **Do not commit `.env`.**
4. Run migrations:
   ```bash
   python manage.py migrate
   ```
5. Start the server:
   ```bash
   python manage.py runserver
   ```

## Environment variables (Phase 4)
Set these in the local `.env` file (server-side only):
- `SUPABASE_URL`
- `SUPABASE_SECRET_KEY` (Supabase `sb_secret_...` server-side key; never expose to frontend)
- `SUPABASE_DOCUMENTS_BUCKET` (default: `student-documents`)
- `SUPABASE_SIGNED_URL_EXPIRES_IN` (seconds, default: `300`)

If Supabase credentials are missing, Phase 1-3 pages continue to work. Document upload/view actions will show a configuration error until credentials are provided.

## Phase 4 notes
- Certificate files are stored in the private Supabase Storage bucket (`student-documents`).
- Django stores only document metadata and verification status.
- Allowed uploads: PDF/JPG/PNG, max 5 MB (configurable via `SCHONO_MAX_UPLOAD_MB`).
- Verification is **manual admin review** (no fake/automatic authenticity check).
- Students can access only their own documents via temporary signed URLs; staff/admin can review/manage per permissions.
- Students can save profile details without uploading documents, but dashboard progression is gated until all required documents are approved.

## Tests
```bash
python manage.py check
python manage.py test documents students accounts --verbosity=1
python manage.py test
```
