# Zeno

**Your smart companion for staying organised. Soon, your personal chief of staff.**

Life doesn’t arrive in neat little forms, so stop filling them in. Tell Zeno what just happened or
what’s coming up, out loud or typed, and watch it land where it belongs. Built on
[Sarvam AI](https://www.sarvam.ai) for the *Stop Procrastinating* track.

### [▶ Try it live](https://try-zeno.vercel.app)

![Zeno home screen with the day dial, top tasks, habits, water, steps and spending](.github/assets/home.png)

## Try this in 30 seconds

Sign up, tap the mic and throw this at it:

> *"I drank two glasses of water, spent 200 on lunch, and remind me to call mum tomorrow at 9."*

One breath, three things sorted. Changed your mind? Say *"undo that"*. English, Hindi or keyboard, your call.

## What you get

- **Today at a glance:** a 24-hour dial, your top three, habits, focus timer, spending, streaks and a day score.
- **The rest of life, covered:** calendar, goals, health, wallet, people, reading, journal, weekly review and lifestyle.
- **A clean finish:** close the day, note a win and line up tomorrow’s top task.

## Powered by Sarvam

| Model | Job |
|---|---|
| **Saaras** (`saaras:v4`) | Hears you |
| **Prism** (`sarvam-prism`) | Works out what you mean and picks the relevant tools |
| **Sarvam-105B** (`sarvam-105b`) | Suggests the actions, asks follow-ups, answers questions about your day |

See [`client.py`](backend/app/services/sarvam/client.py).

## Architecture: AI suggests, backend decides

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

- **No free-form writes.** The model picks from [88 typed tools](backend/TOOLS.md) and nothing else.
- **Nothing is guessed.** Schemas and business rules check every call.
- **No invented "done!".** Confirmations come from execution results.
- **One write path** for buttons and voice, with undo.

**Stack:** React, TypeScript, Vite, Tailwind, shadcn/ui · Python 3.12, FastAPI, SQLAlchemy, Alembic ·
Postgres on Neon · Vercel

## Your data

Zeno never stores your audio, runs no ads or trackers, and lets you download or delete everything.
It is not end-to-end encrypted. Details, including what goes to Sarvam, are on the
[Privacy page](https://try-zeno.vercel.app/legal/privacy).

## Next up: your personal chief of staff

"Hey Zeno" wake word · delivered reminders · spoken replies · installable app

*Not available yet: reminders are saved, but not sent.*

## Run it locally

Needs Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22.22.2+ and Postgres 17.

```bash
cp .env.example .env   # set DATABASE_URL

# terminal 1
cd backend && uv sync && uv run alembic upgrade head && uv run uvicorn app.main:app --reload

# terminal 2
cd frontend && npm install && npm run dev
```

No API key needed: the default demo mode (`SARVAM_MOCK=1`) uses a simple parser and a sample voice
line. For real AI, set `SARVAM_API_KEY` and `SARVAM_MOCK=0`.

[Changelog](CHANGELOG.md)
