# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed
- Dev startup reads the repo `.env`, so the API connects with the configured MySQL user (F0, api).

### Added
- Project scaffold: React + Vite web app, FastAPI API with Alembic, MySQL via Docker Compose (F0, web+api)

- docs: README now has full local run instructions (prerequisites, env, MySQL, backend, frontend, checks).
