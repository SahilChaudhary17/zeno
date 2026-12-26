# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Security
- Passwords hashed with scrypt, HTTP-only session cookies, CSRF header check and login lockout (F0, api).
- API responses carry security headers, and every request is logged with a request ID and no personal data (F0, api).

### Fixed
- The dev proxy reaches the API instead of returning 502 (F0, web).
- The API can sign in to MySQL 8 with its default authentication (F0, api).
- Dev startup reads the repo `.env`, so the API connects with the configured MySQL user (F0, api).

### Added
- Tool executor: `POST /tools/execute`, `GET /tools`, `POST /companion/undo`, `GET /activity`, 30 tools, audit rows, undo with a changed-since check, idempotent request IDs (F2, api).
- Day snapshot now carries day score, streak, per-habit streaks, gratitude, day-closed flag, task estimate and category; migration 0003 (F8, api).
- Four-step onboarding for new accounts: details, daily targets, day-end times, microphone and privacy choices (F0, web+api).
- Home screen with your day: 24-hour dial, daily cards, timeline, today's list, focus timer, habits and day notes; view-only for now (F0, web+api).
- Light and dark theme switch and app navigation (F0, web).
- `GET /day/{date}`, `POST /onboarding/complete`, day-data tables (migration 0002) and demo data via `python -m app.seed` (the demo user, or an existing account by email) (F0, api).
- `python -m app.create_admin <email>` creates or promotes an admin account (F7, api).
- Sign up, log in, log out and log out everywhere, with country-derived currency (F0, web+api).
- `/api/v1/auth/*` and `/api/v1/me` endpoints and the first database migration: users, sessions, settings, login attempts (F0, api).
- Project scaffold: React + Vite web app, FastAPI API with Alembic, MySQL via Docker Compose (F0, web+api)

- docs: README now has full local run instructions (prerequisites, env, MySQL, backend, frontend, checks).
