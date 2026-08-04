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
