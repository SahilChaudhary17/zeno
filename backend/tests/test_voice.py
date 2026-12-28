from httpx import AsyncClient
from test_auth import signup
from test_onboarding_and_day import complete

from app.configs.settings import get_settings
from app.custom_types.tools import CompanionResponse
from app.services.companion import speech, voice
from app.services.sarvam import client as sarvam


def test_alike_phrases_merge_and_unknown_words_are_skipped(monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "wake_phrase", "Hey Zeno")
    monkeypatch.setattr(settings, "wake_phrase_variants", "hey xeno, hello zeno,hey jarvis,")
    keywords = voice.wake_keywords()
    assert [k.label for k in keywords] == ["hey zeno", "hello zeno"]
    assert "HH EH1 Z IY0 N OW1" in keywords[0].sounds
    assert len(keywords[0].sounds) == len(set(keywords[0].sounds)) == 8


async def test_voice_config_follows_the_setting(client: AsyncClient) -> None:
    await signup(client)
    await complete(client)
    config = (await client.get("/api/v1/companion/voice-config")).json()
    assert config["wake_word_enabled"] is False
    assert config["pause_ms"] == 2500
    res = await client.patch("/api/v1/me/settings", json={"wake_word_enabled": True})
    assert res.status_code == 200
    config = (await client.get("/api/v1/companion/voice-config")).json()
    assert config["wake_word_enabled"] is True


async def test_only_the_backends_own_reply_is_spoken(client: AsyncClient, monkeypatch) -> None:
    await signup(client)
    await complete(client)
    headers = {"request_id": "speech-test-1", "text": "add 2 glasses of water"}
    said = (await client.post("/api/v1/companion/text", json=headers)).json()
    assert said["executed"]
    url = "/api/v1/companion/speech"
    spoken = (await client.post(url, json={"request_id": "speech-test-1"})).json()
    assert spoken["asks_more"] is True
    assert spoken["text"].endswith("Anything else?")
    assert spoken["audio"]
    assert (await client.post(url, json={"request_id": "not-a-request"})).status_code == 404
    assert (await client.post(url, json={"text": "say this"})).status_code == 422
    assert (await client.post(url, json={"line": "goodbye"})).json()["asks_more"] is False
    monkeypatch.setattr(get_settings(), "speech_chars_per_day", 1)
    assert (await client.post(url, json={"line": "goodbye"})).status_code == 429


async def test_a_translation_that_changes_a_number_is_dropped(monkeypatch) -> None:
    async def wrong(text: str, language: str) -> str:
        return "3 glass"

    monkeypatch.setattr(sarvam, "translate", wrong)
    assert await speech.in_language("2 glasses", "hi-IN") == ("2 glasses", "en-IN")
    assert await speech.in_language("3 glasses", "hi-IN") == ("3 glass", "hi-IN")
    assert await speech.in_language("3 glasses", "fr-FR") == ("3 glasses", "en-IN")


def test_dates_are_said_as_words() -> None:
    reply = CompanionResponse(
        request_id="r", outcome="executed", reply_text="Done: call Mum at 2026-12-29 09:00."
    )
    assert speech.spoken(reply) == ("call Mum at 29 December 09:00. Anything else?", True)
