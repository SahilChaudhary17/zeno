"""One-way import from Google Calendar into Zeno: nothing is ever written to Google.

`connection` connects, lists and disconnects calendars; `sync` imports events; `mapping` turns
one Google event into Zeno events; `api` is the only code that calls the Calendar API; `tokens`
keeps refresh tokens encrypted.
"""
