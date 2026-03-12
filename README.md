# Mission Control

Mission Control is a real-time multi-agent command center built on FastAPI, PostgreSQL, React, and a Python worker orchestration layer.

It has two parts:

- a dashboard for agents, tasks, reviews, comments, and live feed activity
- a worker system that claims tasks, runs real LLM work through `codex exec` or another runtime, writes artifacts, and moves tasks across the board

This repo is not just a static UI clone. With workers running and `DEMO_MODE=false`, task movement, comments, artifacts, notifications, and review transitions come from actual worker execution.

## What It Does

The system models a small autonomous team:

- agents claim tasks from the queue based on tag affinity
- each agent runs with a persona loaded from `agency-agents-lib`
- workers build a prompt from the task, prior comments, and existing artifacts
- the configured runtime executes the task
- worker output is parsed into:
  - a work log comment
  - an artifact
  - optional `@mentions`
  - a next task state
- backend mutations emit SSE events
- the dashboard updates live

The result is a Kanban-style command center where the board reflects real worker activity rather than only simulated UI events.

## Core Features

- FastAPI backend with SQLModel and Alembic
- PostgreSQL persistence
- React 19 + Vite + Tailwind frontend
- Zustand stores for agents, tasks, and feed
- SSE stream for real-time dashboard updates
- real worker orchestration layer
- runtime adapter for:
  - `codex`
  - `openclaw`
  - `anthropic`
- artifacts and notifications stored in the database
- review flow with `reality-checker`
- proactive task creation by `studio-producer`
- drag-and-drop board interactions
- task modal with comments and output viewer
- Docker Compose for full local stack

## Architecture

### Backend

Location: [backend](/Users/sumedh/openclaw/mission-control/backend)

Main pieces:

- [main.py](/Users/sumedh/openclaw/mission-control/backend/app/main.py)
  - FastAPI app setup
  - startup hooks
  - router registration
- [realtime.py](/Users/sumedh/openclaw/mission-control/backend/app/realtime.py)
  - SSE broadcaster used by mutation endpoints
- [routers](/Users/sumedh/openclaw/mission-control/backend/app/routers)
  - agents
  - tasks
  - comments
  - artifacts
  - notifications
  - feed
  - stats
  - webhooks
- [models](/Users/sumedh/openclaw/mission-control/backend/app/models)
  - `Agent`
  - `Task`
  - `Comment`
  - `FeedEvent`
  - `Artifact`
  - `Notification`

### Worker Layer

Location: [backend/app/workers](/Users/sumedh/openclaw/mission-control/backend/app/workers)

Main pieces:

- [agent_config.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/agent_config.py)
  - single source of truth for the agent roster
  - persona file mapping
  - affinities and schedules
- [persona_loader.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/persona_loader.py)
  - loads persona markdown from `agency-agents-lib`
- [prompt_builder.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/prompt_builder.py)
  - builds the task prompt sent to the runtime
- [runtime.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/runtime.py)
  - runtime adapter for Codex, OpenClaw, or Anthropic
- [output_parser.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/output_parser.py)
  - parses the structured worker output
- [orchestrator.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/orchestrator.py)
  - heartbeats
  - fairness rules
  - task claiming
  - retry/recovery behavior
  - comment/artifact/notification writes

Entry point:

- [workers/run.py](/Users/sumedh/openclaw/mission-control/workers/run.py)

### Frontend

Location: [frontend](/Users/sumedh/openclaw/mission-control/frontend)

Main pieces:

- [App.tsx](/Users/sumedh/openclaw/mission-control/frontend/src/App.tsx)
  - overall app composition
- [components](/Users/sumedh/openclaw/mission-control/frontend/src/components)
  - header
  - agent sidebar
  - board and columns
  - task cards
  - task modal
  - artifact viewer
  - live feed
- [store](/Users/sumedh/openclaw/mission-control/frontend/src/store)
  - Zustand stores for tasks, agents, feed
- [hooks/useSSE.ts](/Users/sumedh/openclaw/mission-control/frontend/src/hooks/useSSE.ts)
  - subscribes to `/api/feed/stream`
  - updates stores on new events

## How It Works

### Task lifecycle

1. A task is created in `inbox`.
2. A matching agent claims it based on tags and affinities.
3. The task moves to `assigned` and then `in_progress`.
4. The worker builds a prompt using:
   - task title and description
   - tags and priority
   - prior comments
   - prior artifacts
   - the agent persona
5. The worker runs the prompt through the configured runtime.
6. The parsed result is written back as:
   - a comment
   - an artifact
   - optional notifications
   - a status transition
7. If review is required, the task moves to `review`.
8. `reality-checker` or `studio-producer` can review it.
9. Approved tasks move to `done`.

### Real-time updates

Every significant mutation broadcasts through SSE:

- task created
- task updated
- task moved
- task claimed
- task deleted
- comment added
- artifact added
- notification/feed event added

The frontend subscribes once and updates the board and live feed without polling.

### Runtime model

The backend itself does not call an LLM directly from task endpoints. The worker layer handles execution through a swap layer in [runtime.py](/Users/sumedh/openclaw/mission-control/backend/app/workers/runtime.py).

Supported runtimes:

- `AGENT_RUNTIME=codex`
- `AGENT_RUNTIME=openclaw`
- `AGENT_RUNTIME=anthropic`

Current default is `codex`.

## Repository Structure

```text
mission-control/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── workers/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── realtime.py
│   │   └── seed.py
│   ├── migrations/
│   ├── pyproject.toml
│   ├── alembic.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── store/
│   │   ├── styles/
│   │   └── types/
│   ├── package.json
│   ├── vite.config.ts
│   └── .env.example
├── workers/
│   ├── run.py
│   └── healthcheck.py
├── docker-compose.yml
└── README.md
```

## Prerequisites

For local development without Docker:

- Python 3.11+
- `uv`
- Node.js 22+
- npm
- PostgreSQL 16+

For Docker flow:

- Docker Desktop or Docker Engine
- access to local Codex auth files if using `AGENT_RUNTIME=codex` in Docker

## Setup

### 1. Clone the persona library

From the project root:

```bash
git clone https://github.com/msitarzewski/agency-agents.git agency-agents-lib
```

This repo is intentionally not committed because it is large external source content.

### 2. Create env files

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

If you want a top-level reference copy:

```bash
cp .env.example .env.local-reference
```

### 3. Choose runtime

For Codex:

```env
AGENT_RUNTIME=codex
```

For OpenClaw:

```env
AGENT_RUNTIME=openclaw
OPENCLAW_GATEWAY_URL=...
```

For Anthropic:

```env
AGENT_RUNTIME=anthropic
ANTHROPIC_API_KEY=...
```

## Running With Docker

This is the easiest full-stack path.

### Important for Codex in Docker

The `workers` service is configured to mount local Codex auth from your host:

- `${HOME}/.codex/auth.json`
- `${HOME}/.codex/config.toml`

That allows the workers container to use your existing Codex CLI login instead of requiring `OPENAI_API_KEY`.

### Start everything

```bash
docker compose up -d --build
```

Services:

- frontend: `http://localhost:5173`
- backend: `http://localhost:8000`
- postgres: `localhost:5432`
- workers: runs in the background, no public port

### Watch workers

```bash
docker compose logs -f workers
```

### Stop everything

```bash
docker compose down
```

## Running Without Docker

### Backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Workers

From the project root:

```bash
PYTHONPATH=backend:. backend/.venv/bin/python -m workers.run --validate
PYTHONPATH=backend:. backend/.venv/bin/python -m workers.run
```

You can also run a single agent:

```bash
PYTHONPATH=backend:. backend/.venv/bin/python -m workers.run --agent content-creator
```

## Key Environment Variables

Backend:

- `DATABASE_URL`
- `DB_AUTO_MIGRATE`
- `DEMO_MODE`
- `AGENT_RUNTIME`
- `AGENCY_AGENTS_PATH`
- `INTERNAL_API_URL`
- `WORKER_LOG_LEVEL`
- `WORKER_MAX_ACTIVE_TASKS`
- `WORKER_MAX_ACTIVE_TASKS_PER_AGENT`
- `CODEX_MODEL`
- `OPENCLAW_GATEWAY_URL`
- `ANTHROPIC_API_KEY`

Frontend:

- `VITE_API_BASE_URL`
- `VITE_SSE_URL`
- `VITE_WORKSPACE_NAME`

## Current Runtime Behavior

### Worker scheduling

The orchestrator includes:

- inbox fairness rules so new work is not starved forever
- cooldown handling for blocked/repeated notification loops
- per-agent active task limits
- stale task filtering for active-task caps
- recovery for failed or timed-out executions

### Failure recovery

If a runtime execution fails or times out:

- the task gets a blocker comment
- assignment is cleared
- the task is moved back to `inbox`
- the claim is released

This prevents tasks from staying stuck in `in_progress` forever.

## How To Use The Dashboard

### Watch live work

1. Open `http://localhost:5173`
2. Look at:
   - agent sidebar
   - mission queue
   - live feed
3. Click a task to open the modal
4. For completed tasks, the modal shows the final output in the result viewer

### Create a new task

There is a `New Task` action under the `Inbox` column.

Best practice:

- write a specific deliverable
- include audience and goal
- add tags that match an agent’s affinity

Examples:

- `content, blog, writing, copy`
- `research, customer, analysis`
- `twitter, social, thread`
- `backend, api, architecture`
- `brand, design, guidelines`

### Delete a task

Open a task modal and use `Delete Task`.

Deletion removes:

- task
- comments
- artifacts
- notifications
- feed events tied to the task

## Useful API Endpoints

### Health

```bash
curl http://localhost:8000/health
```

### Tasks

```bash
curl http://localhost:8000/api/tasks
curl http://localhost:8000/api/tasks/<task_id>
curl http://localhost:8000/api/tasks/<task_id>/comments
curl http://localhost:8000/api/tasks/<task_id>/artifacts
```

### Feed and stats

```bash
curl "http://localhost:8000/api/feed?limit=20"
curl http://localhost:8000/api/feed/stats
curl http://localhost:8000/api/stats
```

### Agents and notifications

```bash
curl http://localhost:8000/api/agents
curl http://localhost:8000/api/agents/<agent_id>/notifications
```

## How To Verify It Is Real

Use this checklist with `DEMO_MODE=false`:

1. Watch workers:

```bash
docker compose logs -f workers
```

2. Confirm logs show real task work, not demo moves:

- `Resuming in-progress task: ...`
- `Task <id> -> review`
- `Task <id> -> done`

3. Check comments:

```bash
curl http://localhost:8000/api/tasks/<task_id>/comments
```

4. Check artifacts:

```bash
curl http://localhost:8000/api/tasks/<task_id>/artifacts
```

5. Kill workers:

```bash
docker compose stop workers
```

6. Confirm activity stops.

7. Restart workers:

```bash
docker compose start workers
```

8. Confirm activity resumes.

If the board only moves when workers are alive, the system is operating through the worker layer rather than UI simulation.

## Notes

- `agency-agents-lib` is expected locally but ignored in git.
- `artifacts/` is ignored in git and used for local persistence.
- the current Docker worker setup assumes host Codex auth is available if `AGENT_RUNTIME=codex`
- demo mode should stay `false` when validating real autonomous behavior

## Troubleshooting

### Workers start but do nothing

Check:

- backend is reachable from workers
- persona files exist
- runtime auth is valid
- `AGENT_RUNTIME` matches your setup

Useful commands:

```bash
python -m workers.run --validate
docker compose logs -f workers
```

### Codex works on host but not in Docker

That usually means the container does not have access to your local Codex auth state.

This repo already mounts:

- `${HOME}/.codex/auth.json`
- `${HOME}/.codex/config.toml`

If those files are missing on your host, containerized Codex auth will fail.

### Task is stuck in `in_progress`

Check:

- worker logs for timeout or runtime errors
- whether the task has comments or artifacts yet
- whether a blocker comment re-queued it

The scheduler now resumes owned `in_progress` tasks and uses per-agent caps to reduce starvation.

## License

No license file is included in this repo yet.
