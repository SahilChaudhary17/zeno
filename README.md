# Zeno

Talk to your day. It plans itself. A voice-first AI planner built on Sarvam.

See [AGENTS.md](AGENTS.md) for the spec, [PITCH.md](PITCH.md) for pitch material and [HANDOFF.md](HANDOFF.md) for current status.

> **Status:** early scaffold. Right now the backend serves `/api/v1/health` and the frontend shows the Home and not-found pages. Auth, onboarding and the companion are still being built.

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Python | 3.12 | |
| [uv](https://docs.astral.sh/uv/) | latest | `pip install uv` (then use `python -m uv` if it isn't on PATH) |
| Node.js | 22.22.2+ | with npm |
| Docker Desktop | latest | runs MySQL 8 |

## Run locally

### 1. Configure environment

```powershell
Copy-Item .env.example .env      # macOS/Linux: cp .env.example .env
```

Defaults work out of the box with `SARVAM_MOCK=1` (no API key needed). To use real Sarvam, set `SARVAM_API_KEY` and `SARVAM_MOCK=0`. Keys are used by the backend only.

### 2. Start MySQL

```bash
docker compose up -d mysql
```

MySQL listens on `localhost:3306` (database `zeno`, user `root`, password `root` by default). You can inspect it with DBeaver; don't change tables by hand.

### 3. Start the backend (http://localhost:8000)

If `uv --version` fails ("not recognized"), use `python -m uv` instead of `uv`. That only works with your **global** Python, where uv is installed. If your prompt shows `(zeno-api)` (venv active), run `deactivate` first, or you get `No module named uv`. Inside the venv you can skip uv and run `alembic ...`, `uvicorn ...`, `pytest` etc. directly, or just `start-dev`.

```powershell
cd backend
python -m uv sync
python -m uv run python -m app.init_db
python -m uv run alembic upgrade head
python -m uv run uvicorn app.main:app --reload --port 8000
```

Check it: <http://localhost:8000/api/v1/health>

**Shortcut:** from `backend`, run `.\start-dev.ps1` (or `start-dev.cmd`). It runs sync, DB init, migrations and the API in one go.

### 4. Start the frontend (http://localhost:5173)

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL Vite prints. Requests to `/api` are proxied to the backend on port 8000.

### Optional

```powershell
# demo data (once implemented)
cd backend; python -m uv run python -m app.seed

# background worker (once implemented)
cd backend; python -m uv run python -m app.worker
```

## Checks

Run each line from the folder shown. In Windows PowerShell 5.1 use `;` instead of `&&`.

```powershell
# backend
cd backend
python -m uv run ruff check .
python -m uv run ruff format --check .
python -m uv run mypy app
python -m uv run pytest

# frontend
cd frontend
npm run lint; npm run typecheck; npm run test
```
## Troubleshooting

- **`docker` not found:** install Docker Desktop, then restart your terminal.
- **Backend can't connect to the DB:** wait until `docker compose ps` shows mysql as healthy, and make sure `DATABASE_URL` in `.env` matches the MySQL credentials.
- **`uv` not found:** run `python -m uv ...` instead, with the venv deactivated (`pip install uv` puts it in a Scripts folder that may not be on PATH).
- **Port in use:** change `--port` for uvicorn (and the proxy target in `frontend/vite.config.ts`), or Vite will pick the next free port automatically.

