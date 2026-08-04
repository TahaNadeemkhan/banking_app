# Dummy Banking Learning App

This repository contains a baseline full-stack workspace for the Dummy Banking Learning App:

- `frontend/`: Next.js + Tailwind CSS app
- `backend/`: FastAPI service

## Prerequisites

- Node.js 20+
- npm 10+
- Python 3.11+

## Environment setup

1. Frontend env:
   - Copy `frontend/.env.example` to `frontend/.env.local`
2. Backend env:
   - Copy `backend/.env.example` to `backend/.env`

## Install dependencies

Install root tooling (for concurrent dev):

```bash
npm install
```

Install frontend dependencies:

```bash
npm install --prefix frontend
```

Install backend dependencies (recommended in a virtual environment):

```bash
python -m pip install -r backend/requirements.txt
```

## Run locally

Run both services together from repository root:

```bash
npm run dev
```

This starts:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

Or run each service individually:

```bash
npm run dev:frontend
npm run dev:backend
```

## Baseline health check

The frontend home page calls the backend health endpoint using `NEXT_PUBLIC_API_BASE_URL` and displays the response from:

- `GET /health`
