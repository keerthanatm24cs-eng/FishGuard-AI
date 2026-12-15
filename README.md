# FishGuard AI: Phase 1 (backend core)
Run: `cd backend && pip install fastapi uvicorn sqlalchemy pyjwt "qrcode[pil]" pytest httpx email-validator && uvicorn app.main:app --reload`
Env: DATABASE_URL (postgresql+psycopg://... in prod; SQLite default), JWT_SECRET, PUBLIC_BASE_URL, DEFAULT_JURISDICTION.
Tests: `cd backend && pytest -q` (4 passing).
Admin accounts cannot self-register; create the first admin directly in the DB.
No regulatory limits are seeded. Admins must enter each with source + effective date. The test limit is a labelled fixture.

## Phase 2: frontend
Run both: `./run-dev.sh` (backend :8000, frontend :5173). First time: `cd frontend && npm install`.
Config: `frontend/.env.example` (VITE_API_URL). Backend CORS origins: CORS_ORIGINS env var.
Only backend change: CORS middleware in `app/main.py` (plus tests/test_cors.py).
Missing backend APIs: list species, list laboratories, list reports (+ rejection reason), pending-report queue, dashboard stats, audit-log read, user profile, /api/fish/identify.

## Species and laboratory catalogues
`cd backend && python -m app.seed` is idempotent (safe to rerun; `./run-dev.sh` runs it). It adds 8 common Indian food-fish species (real taxonomy) and 3 `[DEMO]` laboratories (fictional, not accredited). Existing rows are never modified; species names are matched case-insensitively.
Endpoints: `GET /api/species`, `GET /api/laboratories` (login required).

## Phase 3: admin dashboard, laboratory management, documents, audit
Install: `pip install fastapi uvicorn sqlalchemy pyjwt "qrcode[pil]" python-multipart pytest httpx email-validator` then `cd frontend && npm install`.
Run: `./run-dev.sh`. Tests: `cd backend && pytest -q`. Config: `backend/.env.example` (production refuses to start with a weak JWT_SECRET).
**Schema upgrade:** `app/migrate.py` runs at startup and in `python -m app.seed`. It adds missing columns/tables, never drops or rewrites data, and is idempotent. Back up your DB first.
**Create the first admin** (no public admin signup): insert a `users` row with role `admin` and a hash from `app.main.hash_pw`.
**Admin workflow:** log in as admin -> /admin. Pending reports -> Review -> preview documents -> Approve, or Reject with a reason. Decided reports change only through "Submit correction" (reason >= 10 chars, audited).
**Accreditation:** a lab is "verified" only when an admin sets it with authority, number, validity dates and ticks "evidence reviewed". Demo labs can never be verified. Document upload never verifies a report or a lab.
### Endpoints (all /api/admin/* require role admin)
GET admin/dashboard | GET admin/reports (status, laboratory_id, species_id, date_from, date_to, q, page, page_size) | GET admin/reports/pending | GET admin/reports/{id} | POST admin/reports/{id}/verify | /reject {reason} | /correct {new_status, reason}
GET/POST admin/laboratories | GET/PUT admin/laboratories/{id} | GET admin/reports/{id}/documents | GET admin/audit-logs (action, actor_id, date_from, date_to) | GET admin/limits
POST laboratory/reports/{id}/documents (supplier owner while pending, or admin; PDF/PNG/JPEG, magic-byte checked, 10 MB) | GET documents/{id}/file (admin or owning supplier)
