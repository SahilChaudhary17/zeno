# Zeno

Talk to your day. It plans itself. A voice-first AI planner built on Sarvam.

See [AGENTS.md](AGENTS.md) for the spec and [PITCH.md](PITCH.md) for pitch material.

## Quick start

```bash
cp .env.example .env
docker compose up -d mysql

# backend
cd zeno/backend && uv sync && uv run alembic upgrade head && uv run uvicorn app.main:app --reload --port 8000

# frontend
cd zeno/frontend && npm install && npm run dev
```
