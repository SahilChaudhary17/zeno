# Zeno

**Talk to your day. It plans itself.**

Zeno is a voice-first personal planner built on [Sarvam AI](https://www.sarvam.ai). Say or type what
happened or what is coming, such as *"I drank two glasses of water, spent 200 on lunch, and remind me
to call mum tomorrow at 9"*, and Zeno turns it into separate, checked, undoable updates.

**Live app:** <https://try-zeno.vercel.app>

![Zeno home screen with the day dial, top tasks, habits, water, steps and spending](.github/assets/home.png)

Zeno is named after Zeno of Citium, the founder of Stoicism. Track: *Stop Procrastinating*.

## What you can do

- **Talk or type from any page.** One sentence can log, plan and take notes at once. Follow-ups
  ("make it 60") and "undo that" work too.
- **Run your day from one screen:** a 24-hour dial, top three tasks, habits, water, steps, focus
  timer, spending, upcoming events and a day score with streaks.
- **Plan the rest of your life:** Calendar, Goals, Health, Wallet, People, Reading, Journal, Weekly
  review and Lifestyle pages. Use them by hand or ask the companion.
- **Close the day:** see how the day went, note gratitude and a journal line, and set tomorrow's top
  task.
- **Own your data:** download it or delete your account from your profile.

## Sarvam AI in Zeno

| Model | Used for |
|---|---|
| **Saaras** (`saaras:v4`) | Speech to text, with automatic language detection |
| **Prism** (`sarvam-prism`) | Working out the intent and topic of each message, so only relevant tools are offered |
| **Sarvam-105B** (`sarvam-105b`) | Suggesting tool calls, asking follow-up questions and answering questions about your day |

All three are called from one module:
[`backend/app/services/sarvam/client.py`](backend/app/services/sarvam/client.py).

## The model suggests, the backend decides

```mermaid
flowchart LR
    A[Voice or text] --> B[Saaras<br/>speech to text]
    B --> C[Prism<br/>intent and topic]
    C --> D[Sarvam-105B<br/>suggests tool calls]
    D --> E{Backend<br/>validates}
    E -->|valid| F[Execute, record<br/>how to undo]
    E -->|invalid| G[Reject and say why]
    F --> H[Reply built from<br/>what actually happened]
    G --> H
```

- The model can only choose from a fixed set of [86 tools](backend/TOOLS.md). It has no other way to
  change data.
- Each call is checked against a strict schema and business rules. Unknown tools, bad arguments and
  references to other people's items are rejected, not guessed at.
- When something changes, the confirmation is written from the execution results, so a change is only
  reported if it happened.
- Buttons in the app and the companion share the same write path, and changes can be undone.

## Privacy and security

- Audio is processed for transcription and never stored by Zeno.
- No advertising, third-party trackers or usage analytics.
- Passwords are stored as salted scrypt hashes; sessions use HTTP-only cookies with a CSRF check.
- Sarvam keys stay on the server, and the browser never calls Sarvam.
- Per-user and global limits protect the service from abuse.

The full statement, including what is sent to Sarvam, is on the app's
[Privacy page](https://try-zeno.vercel.app/legal/privacy). Data is not end-to-end encrypted.

## Not built yet

Zeno is an early version. These are planned and **not** available today:

- "Hey Zeno" wake word
- Delivery of reminders and notifications (reminders are saved, not sent)
- Spoken replies and a voice-guided day review
- Installing as an app and offline use
- Usage analytics and an admin dashboard

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui |
| Backend | Python 3.12, FastAPI, pydantic, SQLAlchemy (async), Alembic |
| Database | Postgres (Neon) |
| Hosting | Vercel |
| Checks | Ruff, mypy, pytest, ESLint, TypeScript, Vitest |

## Run locally

You need Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22 (22.22.2 or later) and a Postgres
17 database, either local or a free [Neon](https://neon.com) one.

**1. Configure**

```bash
cp .env.example .env
```

Set `DATABASE_URL` (and, on Neon, `DATABASE_URL_UNPOOLED` with the direct connection string).

With `SARVAM_MOCK=1`, the default, no API key is needed: typed messages go through a simple rule
parser and the microphone returns a sample sentence. For real AI, set `SARVAM_API_KEY` and
`SARVAM_MOCK=0`.

**2. Start the backend** on <http://localhost:8000>

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

**3. Start the frontend** on <http://localhost:5173>, in a second terminal

```bash
cd frontend
npm install
npm run dev
```

Optional demo data: `uv run python -m app.seed` from `backend/`.

## Checks

```bash
# from backend/
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest

# from frontend/
npm run lint
npm run typecheck
npm run test
```

## Deploy (Vercel and Neon)

[`vercel.json`](vercel.json) serves the frontend and the API from one domain, sets the security
headers and schedules the daily erasure of deleted accounts.

1. Create a Neon database and run `uv run alembic upgrade head` against it.
2. Import the repository into Vercel.
3. Set `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `SARVAM_API_KEY`, `SARVAM_MOCK=0` and `CRON_SECRET`.
4. Check that `/api/v1/health` reports `"mock": false`.

## Project layout

```text
backend/    FastAPI app, migrations, tests and the tool reference
frontend/   React app
scripts/    Database backup
```

Changes are listed in the [changelog](CHANGELOG.md).
