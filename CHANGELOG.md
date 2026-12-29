# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Admins use the planner too and reach Admin from the sidebar; charts, a retention grid and a funnel (F7, web+api)
- Admin pages for overview, acquisition with a campaign link builder, product funnel, companion quality (outcomes and undo rate) and health (AI failures, timings, app errors); the database role they run as can't read user content (F7, web+api)
- Zeno's own analytics: visits and signups by UTM tags and channel without cookies; first and last touch and product events only after accepting the banner (F9, web+api)
- Report a bug or send feedback by saying or typing it to Zeno; admins read the reports under Health, without names (G16, web+api)
- One migration, `0001`, holds the whole schema, including analytics, feedback, the admin views and their read-only role (api)
- A shared demo account (Alex), one click from the login and signup pages, filled with months of history so every page and chart has something to show; it refills each day and after visitors go quiet (F0, web+api)
- A Sky button on the banners switches between the live sky and a chosen weather or time of day (web)
- The login and signup pages fit a laptop screen without scrolling (web)
- The demo account can't change its password, be deleted, link Google or sign others out, and at its usage limits suggests creating your own account (F10, web+api)
- New passwords need 8+ characters with a lowercase letter, an uppercase letter, a number and a symbol, checked off live as you type; existing passwords still sign in (F0, web+api)

- The companion can now delete flip cards and change or remove trip stops (api)
- Close the day is now a short talk by voice, typing or buttons: unfinished tasks, gratitude, the day, tomorrow's priority, then a postcard (F5, web+api)
- Saying "close my day" starts it (F5, api)
- A close-the-day talk left halfway carries on from the same question (F5, api)
- Reminders and nudges arrive while Zeno is open, with a bell inbox and a switch for each kind (F6, web+api)
- Desktop pop-up, once allowed, when Zeno is in a background tab (F6, web)
- Habits can be edited, given set weekdays when under seven a week, and stopped (archived) with Undo; streaks and the day score count only the days a habit is for (web+api)
- The companion can rename, reschedule, stop and untick habits, and answers "am I on track" from the week's ticks (api)

- Mood can be set for any of the last seven days from the Home card, and cleared by picking it again, with Undo (web+api)
- The companion knows the week's moods: it answers "how have I been feeling", records yesterday's mood, sets two days in one sentence and clears a mood (api)

- Tasks can be edited from Home: title, day, estimate, category and top three, and an estimate or category can be removed (web+api)
- Goals can be marked completed and reopened, from their card or by asking the companion; a completed goal is kept with its day instead of being deleted, and only an explicit "delete" removes one (web+api)
- Trips can be marked completed once they've started, by button or by telling the companion you're back, and reopened; completed trips are listed under the countdown (web+api)
- The Goals page banner is a winding road up a mountain, at the usual banner size and with the page title and New goal button: each marker is a goal, numbered from the summit down, with the day it was reached or is due (on wider screens); a marker opens the goal's details, and each goal card shows its marker's number (web)
- The companion sees every open goal and the latest completed ones and trips, with their dates, so it can create, update, complete, reopen and delete them (api)
- The companion sees tasks for today and the next seven days, with estimates and categories, so "move Friday's gym to Monday" finds the task; it can also reopen a done task ("actually I didn't finish that") (api)

- Meetings and other timed events from the calendar now show in Home's "Your day" next to blocks, for any day of the week, and can be removed from there; overlapping items sit side by side and shared time counts once (web+api)
- The companion sees the start and end time of upcoming events (api)

- Email sign-up asks only for email and password; name and country are asked once, in onboarding (F0, web+api)
- Onboarding asks for your country (India preselected), which sets your currency, and can ask for your location for the live weather (F0, web+api)
- The focus timer takes a length of your own (1 to 240 minutes) beside the 25 and 50 minute presets, and a running or paused timer can be given 5 minutes more or less (web+api)
- The companion can start, pause, resume, lengthen, shorten and stop the focus timer, and says how long is left (api)
- When the focus timer ends, Zeno chimes, says so aloud and raises a "Focus session done" notification (toast, inbox, desktop pop-up), on any page; a switch in Settings turns this off (web+api)

### Changed

- "Live" no longer appears twice on Home: the date line shows only the date and time until weather is available (web)
- The Privacy page says the app and database are hosted in Singapore (web)
- The Home day dial starts at the bottom: 00 below, 06 left, 12 on top, 18 right (web)
- A habit can no longer be ticked for a day to come, and two active habits can't share a name (web+api)
- A mood can't be set for a day to come, and setting the mood a day already has changes nothing (web+api)
- Saving a task edit that changes nothing is refused, and "top three is full" names the day when it isn't today (web+api)
- Undoing a task move or delete is refused when its day's top three has filled since, so a day never holds four (web+api)
- The 12-goal limit counts only goals still being worked on; reopening a goal, or undoing a completion, is refused past it (web+api)
- Completed goals leave the calendar's next steps and the weekly review (web+api)
- The focus timer is kept by the server, so it carries on across pages, reloads and tabs. A timer that runs to its end saves the session by itself; Stop saves the minutes so far (5 or more) and Reset discards them, both with Undo (web+api)

### Fixed

- "What are my goals?" was answered "That's outside what I can do": questions about goals, trips and anything else the planner keeps now reach the companion, which answers from each goal's progress, target and steps, saying dates in everyday words (api)

### Added
- "Hey Zeno" wake phrase, detected on your device while the app is open; switch it on in the companion (F9, web+api)
- Hands-free conversation: after the wake phrase Zeno speaks its reply in your language where it can, takes follow-ups without the phrase, and stops when you say you're done (F9, web+api)
- Sign up, log in, onboarding and a profile page
- Home screen with a 24-hour dial, top three tasks, habits, water, steps, focus timer, spending, events, streaks and a day score
- Calendar, Goals, Health, Wallet, People, Reading, Journal, Weekly review and Lifestyle pages
- Companion on every page: talk or type, one sentence can make several changes, with follow-ups and Undo
- Speech to text with Sarvam Saaras, intent detection with Sarvam Prism and tool suggestions with Sarvam-105B
- Offline demo mode when no AI key is set
- Close the day reflection
- Light and dark themes with animated scenery that follows the time of day and local weather
- Settings, password change, data download and account deletion, with erasure after 90 days
- Privacy Policy and Terms pages
- Hosting on Vercel with a Neon Postgres database
- Tool reference for all 88 actions

### Changed
- Zeno speaks its replies faster (F9, api)
- Zeno remembers the whole conversation, asks when something is unclear and replies more plainly (F2, api)
- More ways to wake Zeno and to say goodbye (F9, web+api)
- Reminders can be moved or cancelled by voice (F2, api)

### Fixed
- A conversation is no longer cut off, or a command lost, when the browser briefly reports the page as hidden (F9, web)
- Background sound no longer keeps a voice command open (F9, web)
- Zeno understands more ways of saying stop and undo, and can close after doing what you asked (F9, web+api)

### Security
- Scrypt password hashing, HTTP-only session cookies, CSRF check and login lockout
- Security headers, and request logs without message contents
- Changing your password signs out your other devices
- Per-user and global limits on sign-ups, companion requests and voice time
