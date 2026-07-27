# TradeVision AI

AI-powered trading chart analysis PWA. Next.js 15 frontend, FastAPI backend,
PostgreSQL, OpenAI vision analysis (structured outputs, async job pattern).

## Structure

```
tradevision-ai/
├── frontend/              # Next.js 15 + TypeScript + Tailwind + Serwist PWA (deploy: Vercel)
├── backend/                # FastAPI + PostgreSQL + OpenAI (deploy: Railway)
└── .github/workflows/ci.yml  # CI: backend tests against real Postgres, frontend lint/test/build
```

## Status

All 9 original build milestones are complete, plus a follow-up hardening pass:

- Blur/quality detection on chart uploads (Laplacian-variance heuristic, empirically calibrated)
- Analysis now runs as an async background job — `POST /analyze` returns immediately with a `pending` status; the client polls `GET /analyze/{id}` until it's `completed` or `failed`, instead of holding one HTTP request open for the full OpenAI call
- `POST /api/auth/refresh` (with token rotation) and `GET /api/auth/me`, both wired into the frontend (automatic refresh-on-401 with single-flight deduplication for concurrent requests)
- Per-user rate limiting on `/analyze` specifically (default 5/min), separate from the general per-IP limit on everything else
- Frontend test suite (Vitest + React Testing Library), 23 tests covering the refresh-token interceptor and results rendering
- CI pipeline (GitHub Actions): backend tests run against a real Postgres service container plus an `alembic check` for model/migration drift; frontend runs lint, tests, and a production build
- Optional Sentry error tracking on both backend and frontend — inactive unless `SENTRY_DSN` / `NEXT_PUBLIC_SENTRY_DSN` are set
- Password reset emails via Resend, chart image storage via Cloudinary — both with automatic fallback to dev-friendly local behavior when unconfigured

## Full audit pass (post-build code review)

A full authentication/backend/frontend/deployment audit found and fixed the following real, verified issues (not hypothetical — each was reproduced live before fixing, then re-tested to confirm the fix):

- **Two abandoned auth-crypto dependencies removed.** `python-jose` (pinned to the exact version affected by CVE-2024-33663; unmaintained for years) was replaced with `PyJWT`. `passlib` (no release since 2020, confirmed to break outright on Python 3.13 due to its use of the deprecated stdlib `crypt` module) was replaced with direct `bcrypt` calls. Both migrations were verified byte-for-byte backward compatible — hashes/tokens produced by the old libraries are readable by the new code and vice versa, so no existing user would be locked out.
- **Malformed UUIDs in URL paths caused unhandled 500s**, reachable by any authenticated user (e.g. `GET /api/analysis/not-a-valid-uuid`, `DELETE /api/history/not-a-valid-uuid`). Fixed with a shared `safe_uuid()` helper; all four affected endpoints now return clean 404s. Regression tests added.
- **`NEXT_PUBLIC_API_URL` silently baked in a localhost fallback** if missing at build time, with no warning — a real risk for a misconfigured Vercel deploy shipping a build that "succeeds" but is broken for every visitor. Added a build-time guard that fails loudly if it's unset during `next build`. Getting this guard *correct* took three attempts — checking `NODE_ENV` broke `next lint` (which also sets `NODE_ENV=production`), and checking Next's `PHASE_PRODUCTION_BUILD` constant broke it too (`next lint` uses the same phase internally for config loading, confirmed by reading Next's own source). The working fix checks the literal CLI subcommand (`process.argv[2] === "build"`), verified correct across build/lint/dev.
- Two instances of test functions accidentally merged together during earlier edits (a leftover from mid-conversation `str_replace` mistakes) were found and split back into properly isolated, correctly-named tests.
- Pinned the backend's Python version (`.python-version`) so Railway's Nixpacks builder doesn't silently drift onto a different version later.
- Fixed a stale module docstring in `main.py` that still described "Milestone 1... Milestone 2..." status.
- Explicitly verified (not assumed): CORS correctly allows the configured origin and blocks others; every validation error path (missing fields, bad email, malformed JSON, wrong content-type, bad file type, invalid enum) returns 422/400/401/403 and never a raw 500; `alembic check` shows zero model/migration drift; both backend and frontend pass their full test suites from a completely clean install (`pip install -r requirements.txt` / `npm install`) with zero warnings.

## Known limitations (read before going to production)

- **The OpenAI call has not been exercised against the real API.** This build environment cannot reach `api.openai.com`. What's verified: the JSON schema sent to OpenAI is valid (`jsonschema.Draft202012Validator`), and the response-parsing/validation path is correct against a mocked client (`tests/test_ai_service.py`), and the full async job pipeline (pending → completed/failed) works end-to-end with the AI call mocked. **Before relying on this in production, run one real analysis with a live `OPENAI_API_KEY` and confirm the response shape matches expectations** — the model occasionally deviates from instructions in ways schema validation won't catch (e.g. giving a NO_TRADE decision non-null prices).
- **Password reset emails send via Resend** (`app/services/email_service.py`) when `RESEND_API_KEY` is configured. Without it, `ENVIRONMENT=development` falls back to echoing the reset token in the API response so the flow stays testable locally. **The real Resend API call has not been exercised** — this sandbox has no network access to it. What's verified: email content/link building, and the configured/unconfigured/failure paths all behave correctly against a mocked client (`tests/test_email_service.py`). Send one real test email before relying on this in production.
- **Chart images upload to Cloudinary** (`app/services/storage_service.py`) when `CLOUDINARY_CLOUD_NAME`/`CLOUDINARY_API_KEY`/`CLOUDINARY_API_SECRET` are all set, with automatic fallback to local disk if unconfigured OR if a Cloudinary upload fails. **The real Cloudinary API call has not been exercised** — same network constraint as above. Verified: the local-disk fallback works for real (actual file I/O tested), and the Cloudinary call is invoked with correct arguments against a mocked client. Upload one real chart with live credentials before trusting this in production. Local-disk storage does NOT persist across Railway deploys — don't ship without Cloudinary configured.
- **Background jobs run in-process** via FastAPI `BackgroundTasks`. Fine for a single Railway instance. If this scales to multiple instances, move to a real task queue (Celery/RQ/arq + Redis) so a job isn't lost if the instance handling the poll isn't the one that accepted the upload.
- **`npm audit` shows advisories in the ESLint dev-tooling chain** (eslint/eslint-config-next and sub-dependencies). Devdependencies only — never bundled into the production build. Fixing requires a major ESLint bump not yet compatible with `eslint-config-next`.
- **App icons are placeholders.** `public/manifest.json` references icons that don't exist yet — generate real ones before relying on "Add to Home Screen" branding.
- **No payment/subscription gating yet — by design, not oversight.** The reference design shows a premium/crown icon, and premium tiers are planned for later. When you're ready: add a `subscription_status` field to the `User` model, a Stripe Checkout + webhook flow, and gate `/analyze` behind it. Not built now since it wasn't needed yet.

## Local development

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in DATABASE_URL, JWT_SECRET_KEY, OPENAI_API_KEY
alembic upgrade head
uvicorn app.main:app --reload
```
Health check: `GET http://localhost:8000/health`

**Running tests** (needs Postgres running — defaults to `postgresql://postgres:postgres@localhost:5432/tradevision`):
```bash
pytest
```
42 tests should pass. Run `alembic check` too if you've changed a model — it should report no drift.

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
Visit `http://localhost:3000`. The PWA service worker (Serwist) is disabled in dev by design — test it with `npm run build && npm run start` instead.

**Running tests:**
```bash
npm test
```

## Deployment

**Backend → Railway**
1. New Railway project → deploy from GitHub, root directory `backend`.
2. Add a PostgreSQL plugin — Railway injects `DATABASE_URL` automatically.
3. Env vars: `JWT_SECRET_KEY` (generate with `openssl rand -hex 32`), `OPENAI_API_KEY`, `ENVIRONMENT=production` (disables the dev-only reset-token echo — don't skip this), `RESEND_API_KEY`, `EMAIL_FROM`, `FRONTEND_URL` (your Vercel URL), `CLOUDINARY_CLOUD_NAME`/`CLOUDINARY_API_KEY`/`CLOUDINARY_API_SECRET`. Optionally `SENTRY_DSN`.
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Deploy, then run `alembic upgrade head` against the Railway Postgres instance.
6. Confirm Resend and Cloudinary actually work with one real password-reset request and one real chart upload before pointing users at it — neither has been tested against the live APIs from this build environment (see Known limitations).

**Frontend → Vercel**
1. Push repo to GitHub.
2. Import in Vercel, root directory `frontend`.
3. Env vars: `NEXT_PUBLIC_API_URL` (your Railway backend URL), optionally `NEXT_PUBLIC_SENTRY_DSN`.
4. Deploy.
5. Generate real PWA icons at `frontend/public/icons/` (192px, 512px, 512px maskable).

**CI**: `.github/workflows/ci.yml` runs automatically on push/PR to `main` — backend tests against a real Postgres service, frontend lint + test + build. No secrets need to be configured for CI itself (it uses fake test credentials); it does not deploy anything.

Secrets are never committed — both `.env` files are gitignored, only `.env.example`
templates are tracked. Rotate `JWT_SECRET_KEY` and `OPENAI_API_KEY` after your first
production deploy if either was ever shared outside your team.
