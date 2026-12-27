# Plan: companion sessions and the rest of F1

Status: **approved and built** 2026-12-27, except B7 and Dictate, which need the real key. Changes from the owner: idle timeout **10 minutes**; spoken **"undo that"** is included; no past-conversations screen.

## Part A: conversation sessions

### What Sarvam gives us
- Chat is stateless: we resend whatever history we want the model to see. No server-side conversation and no prompt caching for `sarvam-105b`, so every history token is paid on every call. ([chat completions](https://docs.sarvam.ai/api/token-factory/chat-completions.md))
- Prism accepts a string, object or array as `state`, but the docs don't say it reads history. We won't rely on that. ([Decisions API](https://docs.sarvam.ai/api/token-factory/decisions-api.md))

### Data model (migration 0005)
```
companion_sessions
  id           bigint PK
  user_id      FK users
  public_id    char(36)      -- UUID made by the browser; unique per user
  started_at   datetime
  last_turn_at datetime
  ended_at     datetime NULL
  end_reason   varchar(10) NULL   -- closed | idle | limit | logout

companion_turns
  + session_id FK companion_sessions NULL   -- NULL for button (UI) writes
```
One message is a session with one turn. Follow-ups are more turns in the same session. The session table holds no message text; text stays in `companion_turns`. Export and account deletion pick the new table up automatically. Admin views get nothing new.

The name is `companion_sessions` because `sessions` is already the login table.

### Lifecycle
| Event | What happens |
|---|---|
| First message | Browser makes the UUID, server creates the row. Opening the popup alone creates nothing. |
| Follow-up | Same UUID. |
| Popup closed with X | `POST /companion/sessions/{id}/end`; the next message starts a new session. |
| Tab closed or reloaded | The same call with `fetch(..., {keepalive: true})`. Best effort. |
| 10 minutes without a message | Treated as ended when the next message arrives. No background worker needed. |
| 30 turns | Ends, and a new one starts. |
| Logout | Ends open sessions. |

A message with an ended or unknown ID never errors: it starts a new session. Moving between pages does not end a session.

### What the model is given
**Compact history built by the backend, not the raw messages.**

Why not replay the raw messages: handles such as `t2` are renumbered every turn. An old call replayed to the model could make it act on a different item.

For the last 6 turns of the session, capped at about 1,500 characters:
```json
"history": [
  {"user": "gym at 7pm", "done": [{"what": "Added Gym 19:00–20:00", "ref": "b2"}]},
  {"user": "call mum", "done": [{"what": "Added task Call mum", "status": "undone"}]},
  {"user": "move the run", "you_asked": "Which run, morning or evening?"}
]
```
- `done` comes from `tool_executions`, so it is what really happened (Golden Rule).
- `ref` is this turn's handle for the same row, found from the stored undo data. This is what makes "move it to 8" work.
- History is data in the user message, never instructions.
- Older turns are dropped. No AI summarising: it would cost an extra call, and these sessions are short.

### Behaviour changes
- Replaces the current rule (only a clarifying question, within 2 minutes, one level). That rule also looks across all of a user's tabs; sessions fix it.
- Inside a session, the "not sure" and "unsupported" shortcuts are skipped, so "and at 8 instead" reaches the model. Allowed tools include the previous two turns' intents. "Thanks" still gets the free template reply.
- The popup shows the whole session as a thread, not only the last reply.
- Cost: no extra API calls; each follow-up sends a few hundred more tokens.

### Files and tests
`orm/models.py`, migration 0005, new `services/companion/sessions.py` and `history.py`, `orchestrator.py`, `routes/companion.py`, `companion_system.md`, `use-companion.ts`, `companion-dock.tsx`, `types/api.ts`; spec updates in §8.3.3 step 6, §8.4, §13.

Tests: follow-up resolves "it"; closed and idle sessions start fresh; another user's session ID is not reachable; undone items are shown as undone; history stays under the cap; export and delete include the table.

## Part B: finish F1 (brain dump)

| # | Item | Plan | Done when |
|---|---|---|---|
| B1 | Long speech | Browser keeps recording and cuts a segment at each pause (max 25 s each, 3 min total). Ends on Stop or 4 s of silence. All segments go in one request; backend transcribes and joins them. | A 90 s dump with pauses arrives whole |
| B2 | Long text | Limit 1,000 → 4,000 characters; `transcript` column becomes `TEXT`; over the limit is reported, not cut silently | Nothing is dropped silently |
| B3 | Many actions | 8 → 20 calls; more passes for long messages (3 → up to 6); higher `max_tokens`; beyond 20, run 20 and say what was left out | A 12-item dump does all 12 |
| B4 | Understanding | Brain-dump rules in the prompt (priorities → top three, time ranges, weekdays); mock phrasings for "I need to…" and "block 2 to 4" | The demo sentence (§1.1) passes in mock and live |
| B5 | Interface | "Applied N changes · Undo" toast; listening and thinking states; Space and long-press to talk | Demo moment works without opening the panel |
| B6 | Limits | `sarvam_usage` table and logging; 600 s daily voice quota | Quota reply appears; usage rows exist |
| B7 | Live check | Real key and mic: three brain dumps, fix what fails | Owner signs off |

**Dictate:** the spec names it for long dumps. The installed SDK (0.1.52) has it, and its clip endpoint also stops at 30 s, so it fits the B1 segments. Try it in B7 with the real key; keep Saaras as the fallback. Its model ID and price are unconfirmed (`TODO(verify)`). Live streaming Dictate needs raw audio and a server relay: not planned for the hackathon.

## Order
1. Commit the current work, so this starts from a clean base.
2. Part A.
3. B3, B2, B1 (these lose what the user said).
4. B4, B5.
5. B6.
6. B7, with the real key.

If time runs short before Dec 30, cut B6 first, then Space and long-press from B5.

## Choices for the owner
| Choice | Proposed |
|---|---|
| Idle timeout | 10 minutes (decided) |
| History given to the model | Compact, last 6 turns |
| "Actually, make that 3 glasses" | Zeno asks you to say "undo that" and give the right amount. "Undo that" is matched by the backend, with no AI call |
| Past conversations screen | Not in this plan |
