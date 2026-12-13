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
