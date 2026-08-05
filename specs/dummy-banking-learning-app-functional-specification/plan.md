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

## GLA-449 · Enforce access control for protected API routes

**Approach:** Introduce a backend auth module that validates signed session tokens (with expiration) and resolves the signed-in user identity from token claims. Apply that validation as a FastAPI dependency on the protected money/history routes so unauthenticated or invalid sessions are rejected with a consistent 401 payload before route logic executes.

**Files:**
- `backend/app/auth.py`: add session token signing/verification utilities plus dependency helpers to resolve the current user from `Authorization: Bearer ...`.
- `backend/app/main.py`: register protected route stubs for `/balance`, `/deposit`, `/withdraw`, `/transfer`, and `/transactions` that all require the auth dependency and receive the resolved user identity.
- `backend/tests/test_auth_protection.py`: add API tests that assert 401 behavior for missing/invalid/expired tokens and successful dependency-based user resolution for valid tokens.

**Criteria → implementation:**
- Unauthenticated requests to protected endpoints return 401 with consistent error payload → central auth dependency raises the same `HTTPException(status_code=401, detail="Authentication required")` for missing/invalid credentials across all protected routes.
- Authenticated requests reach business handlers with resolved user identity → protected route handlers accept injected session user data from dependency and return a placeholder success payload proving identity resolution.
- Expired or invalid session token is rejected and does not mutate account data → token verification checks signature and expiry before handler execution; invalid/expired tokens short-circuit to 401.

**Risks / edge cases:**
- Token format parsing/signature mistakes can cause false accepts/rejects; mitigate with explicit tests for malformed, tampered, and expired tokens.
- No login flow exists yet in this repo snapshot, so token issuance is internal utility-based for now; keep auth module reusable so upcoming login ticket can issue the same format.
- Protected business routes are not implemented yet; use lightweight stubs now while enforcing guard behavior required by this ticket.
