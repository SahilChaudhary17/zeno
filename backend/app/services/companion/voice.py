"""The wake phrases as sounds, for the on-device keyword spotter.

The spotter reads phonemes, not spelling, so every word in a phrase needs an entry here.
"""

import logging
from itertools import product

from app.configs.settings import get_settings
from app.custom_types.companion import WakeKeyword

log = logging.getLogger("zeno.voice")

# How each word is said, in the model's phoneme set. Several entries cover accents.
# "Zeno" with either stress. The last two were found on a real speaker the others missed.
_ZENO = ("Z IY1 N OW0", "Z EY1 N OW0", "Z IY0 N OW1", "Z IY1 N OW1")
SOUNDS = {
    "hey": ("HH EY1", "HH EH1"),
    "hi": ("HH AY1",),
    "hello": ("HH AH0 L OW1",),
    "ok": ("OW2 K EY1",),
    "okay": ("OW2 K EY1",),
    "yo": ("Y OW1",),
    "zeno": _ZENO,
    "xeno": _ZENO,
    "zino": _ZENO,
    "zenno": ("Z EH1 N OW0",),
}


def wake_keywords() -> list[WakeKeyword]:
    """Each distinct way of saying the configured phrases. Spellings that sound alike merge."""
    settings = get_settings()
    seen: set[str] = set()
    keywords = []
    for phrase in [settings.wake_phrase, *settings.wake_phrase_variants.split(",")]:
        words = phrase.lower().split()
        if not words:
            continue
        if unknown := [w for w in words if w not in SOUNDS]:
            log.warning("wake phrase skipped, no sounds for: %s", ", ".join(unknown))
            continue
        sounds = [" ".join(said) for said in product(*(SOUNDS[w] for w in words))]
        if new := [s for s in sounds if s not in seen]:
            seen.update(new)
            keywords.append(WakeKeyword(label=" ".join(words), sounds=new))
    return keywords
