# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Zeno can be hosted on Vercel, with the frontend and API on one domain (web+api)
- Daily limits across all users on new accounts, companion requests and voice time, so a busy day can't use up the AI balance (F1, api+web+db)
- Real Privacy Policy and Terms pages describing what Zeno actually does, including what is sent to Sarvam (web)
- Dictate a journal entry straight into the Journal page (F1, web)
- Deleted accounts are permanently erased after 90 days (F10, api)

### Changed
- The database is now Postgres (Neon) instead of MySQL; existing local data is not carried over (db)
- When the AI service is out of credit or over its limit, Zeno says it is busy (F1, api)
- The privacy page names the hosting providers and region (web)
- Recordings can run up to 10 minutes, and a journal entry can be far longer (F1, api+web+db)
- No limits on amounts or quantities such as money, water, steps or pages; money can't be negative (F2, api+web)
- The daily voice quota resets at midnight UTC (F1, api)
- Many people can talk to Zeno at once without stalling the rest of the app (F1, api)

### Security
- Changing your password now signs out every other device (F10, api)
- Companion calls are limited per minute, and voice time is measured by the server from the audio itself and reserved before transcribing; the browser no longer reports a duration (F1, web+api+db)

### Fixed
- Several requests at once from one account no longer fail with a server error (F8, api)
- A short journal note is added to the day's entry instead of replacing it (F2, web+api)
- Undoing an earlier entry can no longer delete later steps, sleep, mood, journal, review or preference values (F2, api)
- Undo takes back streak credit, and explains itself instead of failing when the item was made again (F2, F8, api)
- Close the day keeps what you typed when a save fails (F8, web)
- A book finished by logging pages is no longer the current book (F2, api)
- Moving a task to another day respects that day's top three (F2, api)
- Download my data marks deleted items as deleted (F10, api)
- Long messages: actions the AI wrote out as text are no longer thrown away, a question about one item is no longer dropped, and passing remarks can still become notes or tasks (F1, api)
- "Call the bank" is saved as a to-do without asking for a time (F1, api)

### Added
- Your spoken words appear as soon as they are transcribed, before Zeno acts on them; `/companion/voice` is replaced by `/companion/transcribe` followed by `/companion/text` (F1, web+api)
- A meeting with no length lasts 30 minutes and keeps its length when moved; event replies show the time (F1, api)
- Opening the companion no longer starts the microphone: tap the mic, or hold it or Space (F1, web)
- A friendlier companion chat: your words and Zeno's replies as bubbles, a card for each action, an Undo checkpoint and starter suggestions (F1, web)
- The demo-mode notice disappears as soon as a real key is in use (F1, web)
- The companion edits an expense it just logged ("make it 60") instead of asking about it (F2, api)
- Faster, cheaper turns: the model only sees the actions for the topics in your message (F1-F3, api)
- Corrections work by voice or text: change an amount just logged, or take back a glass of water (F2, api)
- The companion now reasons before acting, so follow-ups and corrections are understood instead of asked about (F1-F3, api)
- A follow-up question no longer drops the rest of a two-part request (F1, api)
- A correction no longer logs an earlier water, steps or expense entry a second time (F2, api)
- Each request sends a shorter tool list to the model, and corrections are recognised as logging (F1-F3, api)
- Follow-up messages are understood ("make it 8"), and saying "undo that" takes back the last change (F2, web+api+db)
- Long brain dumps by voice: pause to think, up to 3 minutes, and up to 20 changes at once (F1, web+api)
- "Applied N changes · Undo" pop-up, and hold the mic or Space to talk (F1, web)
- 10 minutes of voice a day, with Sarvam usage counted (F1, api+db)
- Every page opens on an animated scene that follows the time of day and your live local weather (F0, web+api)
- One companion button, with Chat and Day notes in one panel (F1, web)
- Deleting an account now closes it and keeps the data (F10, api+db)
- The companion panel is full height (F1, web)
- Profile page with a nickname used in greetings; account actions moved there from Settings (F10, web+api+db)
- Thin scrollbars that no longer shift the page (F0, web)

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
