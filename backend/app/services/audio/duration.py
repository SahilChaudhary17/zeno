"""How long a recording really is, measured by decoding it.

The voice quota is charged by this, never by anything the browser says. Decoding counts the
samples, so a container header that lies about the length makes no difference.
"""

import io

import av

from app.errors.exceptions import BadAudioError

MAX_CLIP_SECONDS = 31.0  # Sarvam's REST limit is 30 s; a recorder can overrun by a few frames


def _container(data: bytes) -> str:
    """By magic bytes. FFmpeg is never left to guess: some formats it knows open other files."""
    if data.startswith(b"\x1aE\xdf\xa3"):
        return "matroska"  # WebM: Chrome, Edge, Firefox
    if data[4:8] == b"ftyp":
        return "mp4"  # Safari
    if data.startswith(b"OggS"):
        return "ogg"
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return "wav"
    raise BadAudioError()


def seconds_of(data: bytes) -> float:
    """Blocking: call it in a thread. Anything that isn't one short audio track is refused."""
    total = 0.0
    try:
        with av.open(io.BytesIO(data), "r", format=_container(data)) as media:
            if len(media.streams.audio) != 1:
                raise BadAudioError()
            for frame in media.decode(media.streams.audio[0]):
                total += frame.samples / frame.sample_rate
                if total > MAX_CLIP_SECONDS:  # stop early: a tiny file can hold hours
                    raise BadAudioError()
    except (av.FFmpegError, ValueError, ZeroDivisionError) as error:
        raise BadAudioError() from error
    if total <= 0:
        raise BadAudioError()
    return round(total, 3)  # float noise must not round a whole second up when billing
