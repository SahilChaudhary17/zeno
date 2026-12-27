# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Follow-up messages are understood ("make it 8"), and saying "undo that" takes back the last change (F2, web+api+db)
- Long brain dumps by voice: pause to think, up to 3 minutes, and up to 20 changes at once (F1, web+api)
- "Applied N changes · Undo" pop-up, and hold the mic or Space to talk (F1, web)
- 10 minutes of voice a day, with Sarvam usage counted (F1, api+db)
- Every page opens on an animated scene that follows the time of day, with a choice of clear, cloudy, rain or snow (F0, web)

### Changed
- New light (blush) and dark (navy and sand) colours with soft glass cards (F0, web)
- The sidebar no longer scrolls; extra pages go under "More", and the day score rings the account button (F0, web)

### Changed
- One colour palette across the app, in light and dark, with a matching icon (F0, web)

### Added
- Talk or type to Zeno from any page: one sentence can log, plan and take notes, with Undo (F1–F3, web+api)
- Zeno uses the AI's native tool calling, handles several actions in one sentence, and no longer reads "add water" as planning (F2, api)
- Offline demo mode for the companion when no AI key is set (F1, api)
- Health, Wallet, Calendar, Goals, Reading, Journal, Weekly review and People pages replace the "coming soon" screens, with Undo on changes (web+api)
- Lifestyle page: yoga and breathing, running, garden, study and travel (web+api)
- Settings page: targets, budgets and theme, password change, data download and account deletion (F10, web+api)
- Zeno can act on the new pages (groceries, chores, goals, savings, sleep, plants and more) and can plan the day; 84 tools in all; migration 0004 (F2, api)

### Fixed
- A simple command now makes one AI chat request instead of two (F2, api)
- Times understood by Zeno are kept as your local time instead of UTC (F2, api)

### Security
- A reference to one kind of item can no longer act on another kind with the same id (api)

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
