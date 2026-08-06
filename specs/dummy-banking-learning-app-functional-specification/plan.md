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

## GLA-452 · Implement withdraw transaction API with insufficient funds checks

**Approach:** Reuse the existing authentication and amount-validation helpers to add a `POST /withdraw` endpoint. Execute balance check, debit, and ledger insert inside one SQLite transaction (`BEGIN IMMEDIATE`) so a successful withdraw atomically decrements balance and writes exactly one history row; reject insufficient funds before any mutation.

**Files:**
- `backend/app/main.py`: add withdraw request/response schemas and the `POST /withdraw` handler with available-balance guard, atomic debit, and ledger insert.
- `backend/tests/test_withdraw_api.py`: add API tests for insufficient-funds rejection and successful withdraw balance/history behavior.

**Criteria → implementation:**
- Withdraw requests exceeding available balance are rejected with insufficient-funds error and no balance change → check current `balance_minor` in-transaction, return `422` with explicit insufficient-funds message when `amount_minor > balance_minor`, and perform no writes.
- Successful withdraw decreases balance by exactly submitted amount and returns updated balance → update `accounts.balance_minor = balance_minor - amount_minor` and return normalized numeric `balance` from persisted value.
- Successful withdraw writes one history entry containing action type, amount, and timestamp → insert one `transactions` row with `action_type='withdraw'` and `amount_minor`; rely on DB default `created_at` timestamp.

**Risks / edge cases:**
- Race conditions across concurrent withdraws could overdraw if check/debit are separated; keep both in the same immediate transaction.
- Validation failures and insufficient-funds cases must not create ledger rows; ensure early exits occur before updates/inserts.
- Amount formatting edge cases (blank, non-numeric, precision) should stay consistent with deposit by reusing the same parser.
