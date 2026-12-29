"""Campaign tag cleaning and channel grouping, after GA4's default channel group:
https://support.google.com/analytics/answer/9756891. GA4 publishes no order; ours is below.
"""

import re
from dataclasses import dataclass

from app.custom_types.telemetry import TouchIn

_TAG = re.compile(r"^[a-z0-9_.+ -]{1,64}$")
_DOMAIN = re.compile(r"^[a-z0-9.-]{1,100}$")
_PAID = re.compile(r"^(.*cp.*|ppc|retargeting|paid.*)$")
_EMAIL = re.compile(r"email|e-mail|e_mail|e mail")
_AI = ("chatgpt", "openai", "perplexity", "claude", "gemini", "copilot")
_SEARCH = ("google", "bing", "duckduckgo", "yahoo", "ecosia", "brave", "yandex", "baidu")
_SOCIAL = (
    "x", "twitter", "t.co", "facebook", "fb", "instagram", "linkedin", "lnkd.in", "reddit",
    "youtube", "discord", "whatsapp", "telegram", "threads",
)  # fmt: skip
_SOCIAL_MEDIUMS = ("social", "social-network", "social-media", "sm", "social network")


@dataclass(frozen=True)
class Touch:
    channel: str
    source: str | None = None
    medium: str | None = None
    campaign: str | None = None
    campaign_id: str | None = None
    term: str | None = None
    content: str | None = None
    referrer: str | None = None


def _tag(value: str | None) -> str | None:
    """Lowercased, and dropped unless it looks like a tag: no free text or addresses get in."""
    value = (value or "").strip().lower()
    return value if _TAG.match(value) else None


def _is(value: str, sites: tuple[str, ...]) -> bool:
    """A site by name (`google`) or domain (`www.google.co.in`, `t.co`)."""
    if value in sites:
        return True
    labels = value.split(".")
    return len(labels) > 1 and any(label in sites for label in labels[:-1] if len(label) > 2)


def _channel(source: str, medium: str) -> str:
    search, social = _is(source, _SEARCH), _is(source, _SOCIAL)
    if _PAID.match(medium) and (search or social):
        return "Paid Search" if search else "Paid Social"
    if _EMAIL.search(source) or _EMAIL.search(medium):
        return "Email"
    if _is(source, _AI):
        return "AI Assistant"
    if social or medium in _SOCIAL_MEDIUMS or medium == "social media":
        return "Organic Social"
    if search or medium == "organic":
        return "Organic Search"
    if medium in ("referral", "app", "link"):
        return "Referral"
    return "Unassigned" if source or medium else "Direct"


def classify(raw: TouchIn) -> Touch:
    referrer = (raw.referrer or "").strip().lower().removeprefix("www.")
    referrer = referrer if _DOMAIN.match(referrer) else ""
    source, medium, campaign = _tag(raw.source), _tag(raw.medium), _tag(raw.campaign)
    if not (source or medium or campaign) and referrer:  # untagged: go by the referrer
        source = referrer[:64]
        channel = _channel(source, "")
        medium = {"Organic Search": "organic", "Organic Social": "social"}.get(channel, "referral")
    return Touch(
        channel=_channel(source or "", medium or ""),
        source=source,
        medium=medium,
        campaign=campaign,
        campaign_id=_tag(raw.id),
        term=_tag(raw.term),
        content=_tag(raw.content),
        referrer=referrer or None,
    )
