# Tasks

Generated from the functional spec.

- [ ] **GLA-459 · Add automated tests for money workflows and validation invariants** (qa · high · 8 pts)
      Create backend and frontend test coverage for core flows, business rules, and edge cases, including balance invariants, history creation behavior, auth protection, and UI validation states.
      - [ ] API tests cover login/auth guard, balance retrieval, deposit, withdraw, transfer, and transactions endpoints.
      - [ ] Tests assert failed validations do not change balance and do not create success history entries.
      - [ ] UI tests cover key screen states: loading, validation errors, insufficient funds, success, and empty history.
      Depends on: TKT-006, TKT-007, TKT-008, TKT-009, TKT-012, TKT-013
      Spec: Business rules

- [ ] **GLA-458 · Build transaction history frontend with list and empty states** (frontend · medium · 3 pts)
      Implement transaction history page that fetches GET /transactions, renders readable entries with key details, and handles empty history gracefully.
      - [ ] History page displays action type, amount, and timestamp for each returned entry.
      - [ ] Empty history response renders dedicated empty-state message.
      - [ ] History remains accessible only to authenticated users.
      Depends on: TKT-009, TKT-010
      Spec: Screens & states

- [ ] **GLA-457 · Implement deposit/withdraw/transfer forms with client-side safeguards** (frontend · high · 5 pts)
      Build money action forms in Next.js with shared validation rules, API integration, success/error feedback, precision handling, and duplicate-submit prevention during in-flight requests.
      - [ ] Blank, non-numeric, zero, and negative amounts are blocked client-side with clear messages.
      - [ ] Submit button is disabled or debounced during request to prevent duplicate processing.
      - [ ] Successful actions show confirmation and updated balance consistent with backend response.
      Notes: Normalize amount input to two decimal places in UI before submission or show explicit precision validation error.
      Depends on: TKT-006, TKT-007, TKT-008, TKT-011
      Spec: Edge cases & empty states

- [ ] **GLA-456 · Build account home UI with live balance and protected navigation** (frontend · high · 3 pts)
      Implement authenticated account home screen showing current balance, loading state, and quick actions to deposit, withdraw, transfer, and transaction history.
      - [ ] Account home shows loading state then current balance from GET /balance.
      - [ ] Quick actions navigate to deposit, withdraw, transfer, and history screens.
      - [ ] If session is invalid, user is redirected to sign-in before protected content is shown.
      Depends on: TKT-005, TKT-010
      Spec: Screens & states

- [ ] **GLA-455 · Create registration and sign-in frontend screens with auth state handling** (frontend · high · 5 pts)
      Implement Next.js pages/components for registration and login, including field validation, error display, successful authentication routing, and client-side session persistence.
      - [ ] Signed-out visitors can access registration and sign-in screens only.
      - [ ] Invalid credentials and validation errors are rendered with clear corrective messages.
      - [ ] Successful auth routes user to account home and stores session token for API calls.
      Depends on: TKT-003
      Spec: Screens & states

- [ ] **GLA-454 · Implement transaction history API with empty-state support** (backend · medium · 3 pts)
      Build GET /transactions to return authenticated user activity in deterministic sequence with required fields for rendering readable transaction items and empty-state behavior.
      - [ ] Endpoint returns transaction list containing action type, amount, and timestamp for each item.
      - [ ] When user has no history, endpoint returns an empty collection with 200 response.
      - [ ] Returned ordering is consistent and stable across repeated requests.
      Depends on: TKT-002, TKT-004
      Spec: Core user flows

- [ ] **GLA-453 · Implement transfer API with recipient validation and atomic debit** (backend · high · 5 pts)
      Create POST /transfer flow requiring recipient reference and valid amount, enforcing insufficient-funds checks, debiting sender account, and recording transfer history entry.
      - [ ] Missing recipient reference returns validation error and no ledger/balance mutation.
      - [ ] Transfer amount greater than available balance is rejected with insufficient-funds error.
      - [ ] Successful transfer decreases sender balance by exact amount and creates one transfer history record including recipient reference.
      Depends on: TKT-002, TKT-004
      Spec: Edge cases & empty states

- [ ] **GLA-452 · Implement withdraw transaction API with insufficient funds checks** (backend · high · 5 pts)
      Create POST /withdraw flow with amount validation, available-balance check, atomic balance decrement, and transaction ledger insert for successful withdrawals.
      - [ ] Withdraw requests exceeding available balance are rejected with insufficient-funds error and no balance change.
      - [ ] Successful withdraw decreases balance by exactly submitted amount and returns updated balance.
      - [ ] Successful withdraw writes one history entry containing action type, amount, and timestamp.
      Depends on: TKT-002, TKT-004
      Spec: Business rules

- [ ] **GLA-451 · Implement deposit transaction API with validation and ledger write** (backend · high · 5 pts)
      Create POST /deposit flow that validates amount input, atomically updates account balance, and records one successful deposit entry in transaction history.
      - [ ] Non-numeric, blank, zero, and negative amounts are rejected with clear validation messages.
      - [ ] Successful deposit increases balance by exactly submitted amount and returns updated balance.
      - [ ] Exactly one transaction history row is created for each successful deposit and none for failed validations.
      Depends on: TKT-002, TKT-004
      Spec: Business rules

- [ ] **GLA-450 · Build balance retrieval endpoint** (backend · high · 2 pts)
      Implement GET /balance to return the current available balance for the signed-in user with normalized currency precision for UI display.
      - [ ] GET /balance returns the latest persisted balance for the authenticated user.
      - [ ] Response format is consistent with frontend needs and includes numeric amount.
      - [ ] Endpoint returns 401 for signed-out requests.
      Depends on: TKT-002, TKT-004
      Spec: Core user flows

- [ ] **GLA-449 · Enforce access control for protected API routes** (security · high · 3 pts)
      Add FastAPI dependency/middleware to require a valid signed-in session for GET /balance, POST /deposit, POST /withdraw, POST /transfer, and GET /transactions.
      - [ ] Unauthenticated requests to protected endpoints return 401 with consistent error payload.
      - [ ] Authenticated requests reach business handlers with resolved user identity.
      - [ ] Expired or invalid session token is rejected and does not mutate account data.
      Depends on: TKT-003
      Spec: User roles

- [ ] **GLA-448 · Implement dummy registration and login APIs** (backend · high · 5 pts)
      Build POST /login and registration endpoint behavior for dummy authentication, including credential validation, password hashing for local storage, and issuing a session token for protected operations.
      - [ ] Registration creates a new user record and an initialized account balance.
      - [ ] Login with valid credentials returns an authentication token and invalid credentials return a clear error.
      - [ ] Authentication token can be used to access protected money and history endpoints.
      Notes: Add POST /register even though PRD only lists /login; required by user flow in functional spec.
      Spec: Core user flows

- [ ] **GLA-447 · Design SQLite schema for users, account balance, and transaction ledger** (database · high · 5 pts)
      Implement SQLite data model and migrations for learner accounts, current balance storage, and immutable transaction history entries required by deposit, withdraw, and transfer flows.
      - [ ] Database includes tables for users, accounts, and transactions with appropriate foreign keys.
      - [ ] Transaction records include action type, amount, timestamp, and optional recipient reference.
      - [ ] Schema supports querying account balance and ordered transaction history for a signed-in user.
      Notes: Store monetary values as integer minor units (e.g., cents) to avoid floating-point errors.
      Spec: Business rules

- [ ] **GLA-446 · Initialize full-stack workspace and baseline app skeleton** (platform · high · 3 pts)
      Set up the Dummy Banking App structure with a Next.js + Tailwind CSS frontend and FastAPI backend, including environment configuration, shared API base URL config, and local development scripts for concurrent execution.
      - [ ] Repository contains a runnable Next.js app with Tailwind CSS configured and a runnable FastAPI service.
      - [ ] Frontend and backend startup instructions are documented and work on a clean machine.
      - [ ] Frontend can reach backend health endpoint via configured environment variable without hardcoded URLs.
      Notes: Use separate frontend/backend directories; configure CORS in FastAPI for local frontend origin.
      Spec: Overview
