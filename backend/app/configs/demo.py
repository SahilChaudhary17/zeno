"""The shared demo account. Its sign-in is public on purpose: the login page shows it, so it
is not a secret, and nothing private belongs in it."""

DEMO_EMAIL = "alex@zeno.demo"
DEMO_PASSWORD = "ZenoDemo@2026"
DEMO_NAME = "Alex"
# Many people share it, so each of its own limits is this many times one person's. The limits
# across all users still hold.
DEMO_ALLOWANCE = 3
