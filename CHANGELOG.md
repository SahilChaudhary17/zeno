# Changelog

All notable changes are documented here. Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Close the day is now a short talk by voice, typing or buttons: unfinished tasks, gratitude, the day, tomorrow's priority, then a postcard (F5, web+api)
- Saying "close my day" starts it (F5, api)
- A close-the-day talk left halfway carries on from the same question (F5, api)
- Reminders and nudges arrive while Zeno is open, with a bell inbox and a switch for each kind (F6, web+api)
- Desktop pop-up, once allowed, when Zeno is in a background tab (F6, web)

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
