## GLA-446 · Initialize full-stack workspace and baseline app skeleton

**Approach:** Bootstrap a minimal monorepo-style structure with separate `frontend/` (Next.js + Tailwind) and `backend/` (FastAPI) apps, then add shared local-development configuration at the repo root so both services can run together. Wire the frontend to call a backend health endpoint through an environment variable-driven API base URL, and configure backend CORS for the local frontend origin.

**Files:**
- `frontend/*` (new Next.js app files): provide runnable React/Next baseline and Tailwind setup.
- `frontend/src/lib/api.ts`: central API base URL configuration and backend health fetch helper.
- `frontend/src/app/page.tsx`: baseline UI that demonstrates backend connectivity via configured URL.
- `frontend/.env.example`: documents frontend env vars for local setup.
- `backend/*` (new FastAPI app files): provide runnable API baseline.
- `backend/app/main.py`: FastAPI app, CORS setup, and `/health` endpoint.
- `backend/requirements.txt`: backend runtime dependencies.
- `backend/.env.example`: documents backend env vars for local setup.
- `package.json` (repo root): scripts to run frontend/backend concurrently for local development.
- `.gitignore`: baseline ignores for Node/Next and Python local artifacts.
- `README.md`: clean-machine setup and startup instructions.

**Criteria → implementation:**
- Runnable Next.js + Tailwind frontend and runnable FastAPI backend → scaffold both apps with valid startup scripts and dependencies.
- Startup instructions documented and working on clean machine → add step-by-step install/run guidance in `README.md` including combined dev command.
- Frontend reaches backend health endpoint via configured env var (no hardcoded URL) → implement `NEXT_PUBLIC_API_BASE_URL` usage in shared API helper and call `/health` from the homepage.
- Local CORS support for frontend origin → configure FastAPI `CORSMiddleware` with env-driven allowed origin defaulting to local frontend URL.

**Risks / edge cases:**
- Missing env vars can break client->server calls; mitigate with `.env.example` defaults and explicit frontend error when `NEXT_PUBLIC_API_BASE_URL` is unset.
- Port mismatches between services can cause connectivity failures; document default ports and ensure scripts use them.
- CORS misconfiguration can block browser requests; keep allowed origin explicit and configurable.

## GLA-447 · Design SQLite schema for users, account balance, and transaction ledger

**Approach:** Add a small SQLite migration system in the backend that applies ordered SQL migration files at startup. Create an initial schema migration with `users`, `accounts`, and `transactions` tables, enforce foreign keys, and model money in integer minor units (`*_amount_minor`). Keep transaction history immutable by adding triggers that block updates and deletes on the ledger table.

**Files:**
- `backend/app/main.py`: initialize database and apply migrations during app startup.
- `backend/app/db/__init__.py`: expose database helpers package.
- `backend/app/db/config.py`: centralize SQLite database path resolution and env override.
- `backend/app/db/connection.py`: create SQLite connections with FK enforcement and row factory.
- `backend/app/db/migrate.py`: implement migration runner and migration history table.
- `backend/app/db/migrations/0001_initial_schema.sql`: define users/accounts/transactions schema, constraints, indexes, and immutability triggers.
- `backend/.env.example`: document backend SQLite database path setting.
- `backend/tests/test_migrations.py`: verify migration creates expected schema/constraints and immutable transaction behavior.

**Criteria → implementation:**
- Database includes users, accounts, and transactions with foreign keys → create all three tables with FK constraints (`accounts.user_id -> users.id`, `transactions.account_id -> accounts.id`, optional `transactions.recipient_user_id -> users.id`).
- Transaction records include action type, amount, timestamp, and optional recipient reference → add `action_type`, `amount_minor`, `created_at`, and nullable `recipient_user_id` + `recipient_reference` columns.
- Schema supports querying account balance and ordered transaction history for a signed-in user → keep current balance in `accounts.balance_minor`, add indexes on `accounts.user_id` and `(transactions.account_id, transactions.created_at, transactions.id)` for stable ordered history access.
- Monetary values use integer minor units → all persisted money amounts are `INTEGER` with non-negative checks.

**Risks / edge cases:**
- SQLite does not enforce immutability by default; add `BEFORE UPDATE/DELETE` triggers on `transactions` to prevent ledger mutation.
- Future operations may write duplicate accounts per user accidentally; enforce `UNIQUE` on `accounts.user_id` to keep one account per learner.
- Timestamp ordering ties can happen at the same second; include `id` as a tie-breaker in indexed history ordering.

## GLA-451 · Implement deposit transaction API with validation and ledger write

**Approach:** Add a `POST /deposit` FastAPI handler with strict amount validation and a transactional SQLite write path that updates the authenticated user's account balance and inserts exactly one deposit transaction row on success. Use integer minor units for persistence and convert responses to two-decimal numeric balances for API consumers.

**Files:**
- `backend/app/main.py`: add request/response schemas, amount parsing/validation helpers, authenticated account lookup, and the `POST /deposit` endpoint with atomic SQL operations.
- `backend/tests/test_deposit_api.py`: add endpoint tests for validation failures, successful balance updates, and transaction-ledger invariants.

**Criteria → implementation:**
- Non-numeric, blank, zero, and negative amounts rejected with clear validation messages → validate `amount` input with explicit error text per invalid class and return `422` without any account or transaction mutations.
- Successful deposit increases balance by exactly submitted amount and returns updated balance → perform `balance_minor = balance_minor + amount_minor` inside a single DB transaction and respond with updated numeric balance.
- Exactly one transaction history row created per successful deposit and none for failed validations → insert one `transactions` row only after a successful balance update; validation failures exit before writes.

**Risks / edge cases:**
- Concurrency can cause race conditions; avoid read-modify-write by updating balance directly in SQL and committing account+ledger writes together.
- Decimal precision or float conversion drift can corrupt money values; parse with `Decimal`, enforce positive values, and convert to minor units with controlled rounding.
- Account lookup failure for an authenticated identity could otherwise produce partial behavior; return `404` when no account exists and do not write ledger data.

## GLA-454 · Implement transaction history API with empty-state support

**Approach:** Add an authenticated `GET /transactions` endpoint that resolves the caller's account and returns transaction history rows in a deterministic sort order. Shape each item with the minimum readable fields (`action_type`, `amount`, `timestamp`) using existing money conversion helpers, and return an empty list with `200` when no rows exist.

**Files:**
- `backend/app/main.py`: add response schemas and the `GET /transactions` handler with stable SQL ordering and auth/account checks.
- `backend/tests/test_transactions_api.py`: add API tests for required fields, empty-state response, and ordering stability across repeated requests.

**Criteria → implementation:**
- Endpoint returns action type, amount, and timestamp for each transaction item → serialize each DB row to `{action_type, amount, timestamp}` in the response payload.
- No history returns empty collection with 200 → when transaction query returns no rows, respond with `{"transactions": []}` and status `200`.
- Ordering is consistent/stable across repeated requests → always query with deterministic `ORDER BY created_at DESC, id DESC` and verify repeated requests return identical sequence.

**Risks / edge cases:**
- Multiple transactions can share the same timestamp granularity in SQLite; include `id` as a tie-breaker in ordering.
- Authenticated user without an account should not leak or fabricate history; return `404` for missing account.
- Response formatting must stay UI-friendly; convert minor units to decimal float consistently with existing balance response behavior.

## GLA-455 · Create registration and sign-in frontend screens with auth state handling

**Approach:** Add dedicated `/register` and `/login` app-router pages with client-side form validation, async submission states, and inline error/success feedback. Introduce a small auth client utility for storing/removing a session token in `localStorage`, and update API helpers to send that token on authenticated requests. Route successful registration/login to a protected `/account` route and gate that route client-side so signed-out users are redirected to `/login`.

**Files:**
- `frontend/src/lib/api.ts`: extend API helpers with auth request/response types plus login/register calls and authenticated header support.
- `frontend/src/lib/auth.ts` (new): centralized session token persistence helpers and browser-safe token read/write utilities.
- `frontend/src/app/login/page.tsx` (new): sign-in screen, validation, invalid-credential error rendering, and success routing.
- `frontend/src/app/register/page.tsx` (new): registration screen, validation/error rendering, and success routing.
- `frontend/src/app/account/page.tsx` (new): minimal authenticated landing page for successful auth flow and sign-out action.
- `frontend/src/app/page.tsx`: route visitors into auth flow (`/login`) or account home based on stored session.

**Criteria → implementation:**
- Signed-out visitors can access registration and sign-in screens only → keep `/register` and `/login` public, redirect signed-out users away from `/` and `/account` to `/login`, and protect `/account` on client load.
- Invalid credentials and validation errors are rendered with clear corrective messages → validate required fields before submit and render API/server errors inline for both forms.
- Successful auth routes user to account home and stores session token for API calls → persist returned token in `localStorage`, route to `/account`, and have API helper include bearer token header when present.

**Risks / edge cases:**
- Credential rules are not fully specified in the spec; implement minimal required-field validation and preserve backend-provided error details for clarity.
- Client-only storage is unavailable during SSR; keep token access inside browser-safe helpers and use client components for guarded routing.
- Backend auth payload may differ while APIs evolve; handle missing token/user fields defensively and show a clear fallback error.

## GLA-455 · Create registration and sign-in frontend screens with auth state handling (attempt 2 correction)

**Approach:** Keep the existing frontend auth screens and token persistence flow, and close the rejected gap by wiring backend auth for real: implement `POST /register` and `POST /login` in FastAPI, issue a bearer token, and make protected endpoints accept that token so the frontend's stored session token works end-to-end for API calls.

**Files:**
- `backend/app/main.py`: add registration/login request handling, credential validation, password hashing/verification, bearer token issue/validation, and token-based user resolution for protected endpoints.
- `backend/tests/test_auth_api.py` (new): validate register/login behavior and verify a token from auth endpoints can call protected APIs (`/deposit`, `/transactions`) without mocked responses.

**Criteria → implementation:**
- Signed-out visitors can access registration and sign-in screens only → keep current frontend routing/guards unchanged from attempt 1.
- Invalid credentials and validation errors are rendered with clear corrective messages → backend auth endpoints return clear `detail` messages; frontend already renders these inline.
- Successful auth routes user to account home and stores session token for API calls → existing frontend still stores token and routes to `/account`; backend now returns real tokens and protected APIs accept `Authorization: Bearer <token>`.

**Risks / edge cases:**
- Existing backend tests currently use `X-User-Id`; preserve backward compatibility while adding bearer-token support to avoid regressions.
- Token format/signature errors must fail safely; reject malformed/invalid signatures with `401` and no data mutation.
- Duplicate usernames on registration should return a deterministic conflict response rather than leaking DB errors.
