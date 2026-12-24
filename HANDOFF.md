# HANDOFF
Last updated: 2026-12-25 01:00 IST � Tool: Antigravity � Branch: main � Last commit: see git log

## Now
- Active feature: F0 (scaffold, auth, onboarding, original UI, Home wired to API, seed)
- Goal of current step: scaffold finished; next is DB models, auth and onboarding
- State: working (web lint/typecheck/test/build pass; api ruff/mypy/pytest pass)

## Done this session
- [x] Docs renamed to AGENTS.md, HANDOFF.md, PITCH.md; CHANGELOG.md, README.md, .env.example, .gitignore, CI workflow, backup script added
- [x] zeno/backend: uv project, FastAPI app factory + /api/v1/health, async SQLAlchemy session, Alembic async env, settings, worker/seed stubs, section 8.2 package layout, health test
- [x] zeno/frontend: Vite react-ts, `@/` alias, Tailwind v4, ESLint flat config, Prettier, Vitest + RTL, react-router, shadcn config + button/sonner, Home and not-found pages
- [x] docker-compose.yml with MySQL 8 (not started: Docker is not installed on this machine)

## Next steps (in order)
1. Install Docker Desktop, `docker compose up -d mysql`, connect DBeaver (localhost:3306, db zeno).
2. Add ORM models + first Alembic migration (users, sessions, settings, login_attempts), then auth routes (section 13.1).
3. Build login/signup/onboarding pages and shared contexts (section 14.4); add the shadcn theme CSS variables (`npx shadcn@latest init` was not run; only `components.json` + `add button sonner`).
4. Day 1 verification of every `TODO(verify)` in section 10 against Sarvam docs.
5. Create the public GitHub repo and push.

## Blockers / questions for the human
- Docker not installed locally. GitHub repo not created.

## Gotchas learned
- The wake phrase listens only while the app is open in the foreground. Don't promise background listening.
- Sarvam auth header is `api-subscription-key`; Python SDK is `sarvamai`.
- `uv` was installed via `pip install uv`; run it as `python -m uv` if not on PATH.
- Vite template now ships oxlint and TypeScript 7; replaced with ESLint and TypeScript 5.9 per section 5.1.

## Session log (last 10)
- 2026-12-24 � planning (chat) � Spec, Golden Rule tool architecture, pitch, name locked
- 2026-12-25 � Antigravity � Scaffolded zeno/frontend and zeno/backend, compose, CI
