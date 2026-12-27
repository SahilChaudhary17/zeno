# PITCH.md: Zeno


> Ready-to-use pitch material: README, demo video script, slides, form fields, social posts.
> Technical source of truth is `AGENTS.md`. Keep this file consistent with it.
> No invented numbers: add metrics only once you have measured them.

---

## One-liners

- **Tagline:** Talk to your day. It plans itself.
- **Name story:** Zeno is named after Zeno of Citium, founder of Stoicism, the philosophy of daily discipline and evening reflection. A Stoic coach in your pocket.
- **One sentence:** Zeno is a voice-first AI planner: say "Hey Zeno", speak naturally, and your schedule, habits, budget and reading update themselves; each evening it closes the day with you.
- **Track line (Stop Procrastinating):** An agent that does the boring part of planning for you: logging, scheduling and reviewing, so you only have to talk.

## 30-second elevator pitch

Planner apps fail because they turn self-improvement into data entry. You tap, type and tick boxes until you stop opening the app. Zeno removes the typing. You talk to it the way you'd talk to a friend ("gym moved to 7, lunch was 12 bucks, read 20 pages") and an AI agent built on Sarvam's speech and language models updates your timeline, habits, budget and reading in seconds, with one-tap undo. At night it asks three questions, writes your journal and plans tomorrow. It installs on any phone or computer, and it's private by design: audio is never stored, and even our admins can't see your data.

---

## Problem

- **Planning apps demand manual input.** Every water glass, expense, page and task needs a tap or a form. The effort of tracking competes with the habit being tracked.
- **Resolutions die quietly.** The tools rarely close the loop: there is no daily review and no plan for tomorrow, so goals drift.
- **Life is fragmented across apps:** a habit app, a budget app, a reading app, a calendar. Nothing sees the whole day.
- **Voice assistants can set a timer but can't run your day.** They don't understand a rambling, multi-part sentence and turn it into structured updates across your life.

## Solution

A single calm daily screen (timeline dial, top three, habits, water, steps, reading, budget, upcoming events, notes) run by a **voice agent**:

1. **Speak or say "Hey Zeno."** One natural sentence can carry several updates.
2. **The agent suggests; the backend acts.** Speech-to-text → intent triage → a reasoning model *suggests* calls from a fixed set of 25 backend-defined tools → the backend validates every call and executes the valid ones instantly, with undo for every change → "Applied 4 changes · Undo".
3. **It closes the loop.** At the user's chosen time, a real-time notification starts **Close the day**: a short spoken review that fills a daily postcard, records gratitude, writes the journal entry and drafts tomorrow.
4. **It keeps you going.** Streaks, day score and gentle, timely nudges (block starting, bill due, streak at risk), respecting quiet hours.

## Who it's for

Busy people anywhere who want the benefits of planning without the admin: professionals, students and parents. English first globally; voice also works in Indian languages supported by Sarvam, and replies can be translated into the user's language.

## What makes it different

- **Voice-to-action, not voice-to-text.** One sentence → many structured, validated, undoable updates.
- **The AI suggests, the backend decides (our Golden Rule).** The model can only pick from 25 predefined tools. The backend validates each call against strict schemas and business rules, executes it in a single transaction with undo, and writes the reply from what *actually* happened, so the AI can't claim something it didn't do. Every change, including deletes, can be undone or unchecked at any time. Text from notes or photos can't hijack it.
- **Closes the day.** Built-in evening review turns tracking into reflection and tomorrow's plan.
- **Private by construction.** Audio is never stored. Admin dashboards read only through restricted database views, so user content is technically inaccessible to admins. Telemetry is self-hosted, opt-in and content-free.
- **Install anywhere.** One codebase, installable on Android, iOS, Windows, macOS and Linux.

---

## Sarvam AI products used

| Sarvam product | What it does in Zeno | Status |
|---|---|---|
| **Saaras** (speech-to-text) | Transcribes voice commands and Close the day answers; checks for the wake phrase | Core (MVP) |
| **Dictate** | Clean transcription for longer brain dumps | Core (MVP) |
| **Sarvam 105B** | The agent's brain: turns a transcript + today's state into structured actions and a reply; runs the Close the day conversation | Core (MVP) |
| **Sarvam Prism** (Decisions API) | Triage: classifies each input as plan / log / note / question with a confidence score; low confidence → ask instead of act | Core (MVP) |
| **Bulbul** (text-to-speech) | Spoken replies and the Close the day voice | Core (MVP) |
| **Document AI** (Sarvam Vision) | Snap a receipt → expense logged automatically | Stretch (hackathon) |
| **Mayura / Sarvam Translate** | Companion replies in the user's language | Stretch (hackathon) |
| **Token Factory** (EmbeddingGemma, open-weight LLMs) | Memory: "What did I say about the Lisbon budget?" over notes and journal | Roadmap |
| **Voice Agents** | Opt-in phone call when a focus block is skipped | Roadmap |

Hackathon count: **5 core + 2 stretch = up to 7 Sarvam products in the submitted code.**

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React, TypeScript, Vite, shadcn/ui (Tailwind, Radix), React Router, Vitest |
| App delivery | Progressive Web App: installable on mobile and desktop, offline app shell |
| Voice in browser | MediaRecorder + Web Audio (local voice-activity detection), no extra libraries |
| Backend | Python 3.12, FastAPI (async), pydantic, SQLAlchemy 2 (async), Alembic |
| Database | Postgres (Neon), hosted with Vercel |
| Real time | Server-Sent Events for in-app notifications and live admin metrics |
| AI | Sarvam AI (table above) through one metered integration layer |
| Ops | Vercel, GitHub Actions CI (lint, type-check, tests), daily backups |

## Architecture (one slide)

```
 Phone / desktop (installable React app)
   │  "Hey Zeno…" (local voice detection)          ▲ real-time notifications (SSE)
   ▼                                             │
 FastAPI ── Saaras / Dictate ─► transcript
        ── Prism ─────────────► intent + confidence
        ── Sarvam 105B ────────► suggested tool calls (from a fixed registry)
        ── Tool executor ──────► validate → policy → execute → undo log ──► Postgres
        ── Reply composer ─────► reply built from real execution results
        ── Bulbul ─────────────► spoken reply
        ── Usage meter ────────► Sarvam cost per product (admin)
 Admin (views-only DB user: no user content) · Telemetry (opt-in, content-free)
```

## Privacy & trust (talking points)

- **Golden Rule:** the AI never acts on its own. It suggests tool calls; the backend validates, executes and reports. Every change is audited and undoable.

- Audio is processed in memory and discarded, never stored.
- The wake phrase listens only while the app is open, with a visible indicator, and is opt-in.
- Admins see user counts, streaks and API costs, never tasks, notes, money or transcripts. This is enforced by database permissions, not just the UI.
- Analytics are self-hosted, opt-in and content-free (events and counts only).
- Users can download all their data or delete their account from Settings.
- Sarvam AI is disclosed as the AI processor.

---

## Hackathon objectives cross-check

| Hackathon objective | How we meet it | Status |
|---|---|---|
| Fits a resolution track | **Stop Procrastinating**: "an agent that gets everyday tasks done for you." The companion is that agent: it logs, schedules, reviews and plans so the user doesn't have to | ✅ |
| Uses at least one Sarvam product | 5 core products in the MVP | ✅ |
| More Sarvam products = more points | Up to 7 in code (with stretch features); each used for a real job, not bolted on | ✅ (stretch dependent) |
| Build streak (daily commits) | Daily plan Dec 25–30 in `AGENTS.md` §17 | Plan in place |
| Progress shown (leaderboard) | Daily progress updates via the update form | Plan in place |
| Social posts | Daily build-in-public posts tagging @SarvamAI and @SarvamForDevs | Plan in place |
| Product feedback | Submit Sarvam product feedback (counts once) | To do |
| Judges' full review (90%) | Working demo, clean architecture, safe agent design, privacy story, installable app | Depends on execution |
| Public GitHub repo, demo video, optional live link | Submission checklist in `AGENTS.md` §17 | To do |

**Risks to manage**
- **Scope.** Admin, telemetry and privacy controls are product-grade extras. If time runs short, cut stretch features (receipt capture, reply language) first, never the core demo (F1, F2, F5).
- **Wake-word cost and privacy.** The MVP sends short speech clips for wake detection while listening mode is on. Keep it opt-in, metered and clearly explained; on-device detection is on the roadmap.
- **Unverified API details.** Tool-calling support and some endpoint formats must be checked in Sarvam's docs on day 1 (`TODO(verify)` items in `AGENTS.md`).

---

## Demo video script (≤ 2 min)

| Time | Show | Say |
|---|---|---|
| 0:00–0:10 | Phone with the installed app, Home screen | "Planner apps turn your goals into data entry. What if you could just talk to your day?" |
| 0:10–0:35 | Say "Hey Zeno, gym moved to 7, lunch was 12 bucks, read 20 pages, remind me to buy Ana's gift tomorrow." Cards update; toast "Applied 4 changes · Undo" | "One sentence, four updates. Saaras hears it, Prism triages it, Sarvam 105B suggests tool calls, and our backend validates and executes them, with undo." |
| 0:35–0:45 | Tap Undo, then redo | "The AI only suggests. Our backend decides, executes and reports what really happened." |
| 0:45–1:15 | Notification "Ready to close the day?" → spoken 3-question review → postcard | "Every evening it closes the loop: a quick spoken review, gratitude, journal and tomorrow's plan, voiced by Bulbul." |
| 1:15–1:35 | Streak + day score; desktop install | "Streaks keep you going, and it installs on any phone or computer." |
| 1:35–1:55 | Admin: Sarvam cost per product, streak distribution, funnel; no user content | "Even our admins can't see your data, only usage, streaks and costs. Privacy is enforced by the database itself." |
| 1:55–2:00 | Logo + tagline | "Zeno. Talk to your day." |

## Roadmap

- On-device wake word (no audio leaves the device before "Hey Zeno")
- Morning briefing; memory Q&A (Token Factory)
- Photo capture for book pages and tickets (Document AI)
- Opt-in nudge phone calls (Voice Agents)
- Web Push, full UI localization, field-level encryption, calendar sync

## Social post templates

- **Day 1:** "Day 1 of the @SarvamAI year-end hackathon: building Zeno, a voice-first planner where one sentence updates your whole day. Scaffolded React + FastAPI + MySQL today. #BuildInPublic @SarvamForDevs"
- **Mid-build:** "Said 'gym moved to 7, lunch was 12 bucks, read 20 pages' and watched 3 cards update with undo. Saaras + Prism + Sarvam 105B doing the heavy lifting. @SarvamAI @SarvamForDevs"
- **Launch:** "Zeno is live: talk to your day, and it plans itself. Installable on any device, private by design. Demo 👇 @SarvamAI @SarvamForDevs"