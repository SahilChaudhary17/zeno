# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Security
- Passwords hashed with scrypt, HTTP-only session cookies, CSRF header check and login lockout (F0, api).

### Fixed
- The dev proxy reaches the API instead of returning 502 (F0, web).
- The API can sign in to MySQL 8 with its default authentication (F0, api).
- Dev startup reads the repo `.env`, so the API connects with the configured MySQL user (F0, api).

### Added
- `python -m app.create_admin <email>` creates or promotes an admin account (F7, api).
- Sign up, log in, log out and log out everywhere, with country-derived currency (F0, web+api).
- `/api/v1/auth/*` and `/api/v1/me` endpoints and the first database migration: users, sessions, settings, login attempts (F0, api).
- Project scaffold: React + Vite web app, FastAPI API with Alembic, MySQL via Docker Compose (F0, web+api)

- docs: README now has full local run instructions (prerequisites, env, MySQL, backend, frontend, checks).
