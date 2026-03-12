# Mission Control

Mission Control is a real-time AI agent operations dashboard built with FastAPI, PostgreSQL, Alembic, React, Vite, Tailwind CSS, Zustand, SSE, and a worker layer that shells out to Codex, OpenClaw, or Anthropic.

## Run locally

1. Copy `.env.example` values into `backend/.env` and `frontend/.env`.
2. Start PostgreSQL or use Docker Compose.
3. Backend:
   `cd backend && uv sync && uv run uvicorn app.main:app --reload`
4. Validate personas:
   `python -m workers.run --validate`
5. Workers:
   `python -m workers.run`
6. Frontend:
   `cd frontend && npm install && npm run dev`

## Docker

`docker compose up --build`

The frontend runs on `http://localhost:5173`, the backend runs on `http://localhost:8000`, and the worker service runs alongside the backend when started through Docker Compose.
