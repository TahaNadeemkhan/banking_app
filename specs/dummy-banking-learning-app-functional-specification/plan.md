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

## GLA-457 · Implement deposit/withdraw/transfer forms with client-side safeguards

**Approach:** Build a reusable client-side money-action form component used by dedicated deposit, withdraw, and transfer pages. Centralize amount validation and precision normalization in shared utilities so each form enforces the same rules before hitting the API. Integrate each form with the corresponding backend endpoint and surface success/error feedback from responses, while preventing duplicate submits by disabling controls during in-flight requests.

**Files:**
- `frontend/src/lib/money.ts`: shared amount parsing/validation helpers and two-decimal normalization logic used by all money-action forms.
- `frontend/src/lib/api.ts`: add typed money-action API request helper(s) for deposit/withdraw/transfer with consistent error handling.
- `frontend/src/components/money-action-form.tsx`: reusable form UI/logic for amount input, optional recipient input, client validation, in-flight submit lock, and success/error messages.
- `frontend/src/app/deposit/page.tsx`: deposit page that configures the shared form to call `POST /deposit`.
- `frontend/src/app/withdraw/page.tsx`: withdraw page that configures the shared form to call `POST /withdraw`.
- `frontend/src/app/transfer/page.tsx`: transfer page that configures the shared form to call `POST /transfer` and require recipient reference.
- `frontend/src/app/page.tsx`: add links/navigation entry points to the three money-action pages so flows are reachable.

**Criteria → implementation:**
- Blank, non-numeric, zero, and negative amounts are blocked client-side with clear messages → enforce shared validation (`required`, numeric format, `> 0`) and render inline corrective errors without issuing API requests.
- Submit button is disabled or debounced during request to prevent duplicate processing → disable submit and relevant inputs while request is pending and ignore re-submit until completion.
- Successful actions show confirmation and updated balance consistent with backend response → render success state using returned `balance` and clear prior error state after successful API completion.
- Precision handling (normalize or explicit precision validation) → normalize valid numeric input to two decimal places before request payload submission and keep behavior consistent across all forms.

**Risks / edge cases:**
- Backend auth/session behavior may vary by earlier/later tickets; API helper should still expose clear backend errors to users rather than failing silently.
- Transfer requires recipient while deposit/withdraw do not; keep this rule configurable in shared form to avoid regressions.
- Network failures and non-JSON API errors could hide actionable feedback; include robust fallback error messaging.

## GLA-457 · Implement deposit/withdraw/transfer forms with client-side safeguards (attempt 2 correction)

**Approach:** Keep the existing frontend form work unchanged and restore the missing backend integration surface by implementing `POST /withdraw` and `POST /transfer` in FastAPI. Reuse existing amount parsing and account lookup conventions, enforce insufficient-funds and recipient validation, and return updated balance values so withdraw/transfer success states can show backend-confirmed balances.

**Files:**
- `backend/app/main.py`: add request model(s) and handlers for `POST /withdraw` and `POST /transfer`, including transactional balance debit + ledger insert logic and validation errors.
- `backend/tests/test_withdraw_transfer_api.py`: add endpoint tests proving success paths, insufficient-funds behavior, recipient-required behavior, and no-mutation guarantees for failed actions.

**Criteria → implementation:**
- Money forms must integrate with functional API endpoints for all three actions → implement `POST /withdraw` and `POST /transfer` alongside existing `POST /deposit` contract so frontend calls no longer return 404.
- Withdraw/transfer failures are clearly handled with no incorrect balance mutations → return validation/insufficient-funds errors and assert DB state remains unchanged in tests.
- Successful withdraw/transfer actions can show updated-balance confirmations → return `{"balance": <updated amount>}` from both endpoints after atomic debit + transaction write.

**Risks / edge cases:**
- Concurrent requests could overdraw balance if writes are non-atomic; use `BEGIN IMMEDIATE` and in-transaction read/check/update.
- Transfer recipient input may be blank/whitespace; trim and reject empty values with a clear message.
- Maintaining conventions with existing deposit endpoint is important for frontend compatibility; keep response shape and error style aligned.
