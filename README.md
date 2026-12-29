# Zeno

**Your smart companion for staying organised. Soon, your personal chief of staff.**

Life doesn’t arrive in neat little forms, so stop filling them in. Just say *“Hey Zeno”*, tell it what
happened or what’s coming up, and watch it land where it belongs. Under the hood it’s
[Sarvam AI](https://www.sarvam.ai) all the way through. Built for the *Stop Procrastinating* track.

### [▶ Try it live](https://try-zeno.vercel.app/?utm_source=github&utm_medium=referral&utm_campaign=yearend_hackathon&utm_content=readme_top)

**Demo:** [watch the 54-second video](.github/assets/zeno-demo.mp4), then jump into the
[demo account](#skip-the-sign-up).

![Zeno home screen with the day dial, top tasks, habits, water, steps and spending](.github/assets/home.png)

## Skip the sign-up

Borrow Alex’s life for a bit. Hit **Just looking? Use the demo account** on the
[login page](https://try-zeno.vercel.app/?utm_source=github&utm_medium=referral&utm_campaign=yearend_hackathon&utm_content=readme_demo) and you’re in.

Alex has months of habits, spending, sleep, goals, books and a Lisbon trip, so every chart has
something to say. It’s shared, so keep your own secrets out of it. It tidies itself up for each new
day, and again once the last visitor has gone quiet. Hit a limit? Make your own account, it takes a
minute.

## Try this in 30 seconds

Open the demo or sign up, tap the mic and throw this at it:

> *“I drank two glasses of water, spent 200 on lunch, and remind me to call mum tomorrow at 9.”*

One breath, three things sorted. Changed your mind? Say *“undo that”*. English, Hindi or keyboard, your call.

## Now go hands-free

Flip on **Hey Zeno** in the companion and put your mouse down (desktop Chrome works best):

> **You:** Hey Zeno, add a task to call Brijendra.<br>
> **Zeno:** Added task call Brijendra. Anything else?<br>
> **You:** Remind me about it tomorrow at 5 pm.<br>
> **Zeno:** I’ll remind you… Anything else?<br>
> **You:** Actually, make it 5:15.<br>
> **Zeno:** Moved it. Anything else?<br>
> **You:** That’s all.

It remembers the whole chat, so *“it”* means what you think it means. Not sure what you meant? It asks.
No winging it. And until you say the magic words, nothing leaves your device.

## Sarvam runs the show

Five Sarvam AI products: **Saaras**, **Sarvam Prism**, **Sarvam 105B**, **Sarvam Translate** and **Bulbul**.
One sentence, start to finish:

```mermaid
flowchart LR
    You([You talk]) --> STT[Saaras<br/>hears you]
    STT --> P[Prism<br/>gets the gist]
    P --> LLM[Sarvam-105B<br/>makes the call]
    LLM --> B{Zeno backend<br/>checks and does it}
    B --> T[Sarvam-Translate<br/>in your language]
    T --> TTS[Bulbul<br/>talks back]
    TTS --> You
```

| Sarvam product | Its gig | In the code |
|---|---|---|
| **Saaras** (`saaras:v4`) speech to text | Hears your commands and journal dictation, and spots the language | [`transcribe`](backend/app/services/sarvam/client.py) |
| **Sarvam Prism** (`sarvam-prism`) decisions | Plan, log, note or question? Hands over only the tools that fit | [`triage`](backend/app/services/sarvam/client.py) |
| **Sarvam 105B** (`sarvam-105b`) chat with tools | The brains: picks the actions, follows the conversation, asks when unsure | [`orchestrator.py`](backend/app/services/companion/orchestrator.py) |
| **Sarvam Translate** (`sarvam-translate:v1`) | Flips the reply into your language | [`speech.py`](backend/app/services/companion/speech.py) |
| **Bulbul** (`bulbul:v4-flash`) text to speech | Says it out loud | [`speak`](backend/app/services/sarvam/client.py) |

It all goes through [`client.py`](backend/app/services/sarvam/client.py). One door in, one door out.

**Stuff we learned the fun way:**

- Ask for three things at once and a model may do just one. So Zeno goes back and asks for the rest.
- Forcing tool calls made Sarvam-105B pick worse. Letting it think won.
- If translation fumbles a number, you get the English. Nobody wants a surprise zero on their lunch bill.

## Speaks your language

Talk in **Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi or Odia**, or in
English. With spoken replies on, Zeno answers aloud in the language you used. The screens and typed replies
are in English, and the wake phrase is *“Hey Zeno”*.

## What you get

- **Today at a glance:** a 24-hour dial, your top three, timeline, habits, water, steps, mood, spending,
  weather, streaks and a day score.
- **Focus on tap:** *“start a 25 minute focus”*, then pause, stretch or stop it by voice.
- **Plan it:** calendar, day planning that fits tasks into free time, goals with milestones, and a weekly review.
- **Money:** expenses, bills and savings jars.
- **Health:** sleep, meals with a grocery list, and workouts.
- **Mind:** a journal you can dictate, gratitude, moods and a reading shelf.
- **People and home:** who to call, birthdays, rotating chores and plants.
- **Lifestyle:** yoga and breathing, running goals, study subjects with flash cards, and trip itineraries.
- **A clean finish:** say *“close my day”* and talk it through: leftovers, gratitude, how it went and
  tomorrow’s top task. You get a postcard.
- **Tell us when it breaks:** say *“report a bug: the calendar won’t scroll”* and it reaches the team, without your name.
- **Nudges that find you:** reminders, bills, water and streaks, while Zeno is open.

## The AI suggests, the backend decides

Smart model, short leash.

```mermaid
flowchart LR
    A[Sarvam-105B<br/>suggests tool calls] --> E{Backend<br/>validates}
    E -->|valid| F[Execute, record<br/>how to undo]
    E -->|invalid| G[Reject and say why]
    F --> H[Reply built from<br/>what actually happened]
    G --> H
```

- **No free-form writes.** The model picks from [102 typed tools](backend/TOOLS.md) and nothing else.
- **Every call gets carded.** Schemas and business rules check it before anything is saved.
- **No invented “done!”.** Confirmations come from what actually ran.
- **One write path** for buttons and voice, with undo.

**Stack:** React, TypeScript, Vite, Tailwind, shadcn/ui · Python 3.12, FastAPI, SQLAlchemy, Alembic ·
Postgres on Neon · Vercel (Singapore) · [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) for the wake word

## Your data

Zeno never stores your audio, runs no ads or trackers, and lets you download or delete everything.
It is not end-to-end encrypted, and during a hands-free chat whatever the mic hears goes to Sarvam.
The full story is on the [Privacy page](https://try-zeno.vercel.app/legal/privacy).

Zeno’s own analytics counts where visitors come from without cookies, and follows feature use only if you
accept.

## Built to be run, not just demoed

The team behind Zeno gets an Admin page that answers what an owner actually asks:

| Tab | The question |
|---|---|
| **Overview** | Are people coming back? Daily, weekly and monthly actives, day 1 and day 7 retention, signup cohorts |
| **Acquisition** | Which link brought them? UTM tags, channels, first and last touch, and a link builder |
| **Product** | Where do they drop off, and what do they use? |
| **Companion** | Did Zeno get it right? How requests ended, what people undid, what was refused |
| **Health** | Is anything broken or slow? Bug reports people send by voice, Sarvam failure rates and timings, app errors |

Apart from the reports people chose to send, everything there is a count. The reports read only summary views, which leave out tasks, notes, money and what you said.

## Next up: your personal chief of staff

Reminders that reach you with Zeno closed · installable app

*Not available yet: nothing is delivered once the tab is closed.*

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

The demo account is made and filled the first time someone opens it. To refill it by hand, run
`uv run python -m app.seed` in `backend`.

[Changelog](CHANGELOG.md)
