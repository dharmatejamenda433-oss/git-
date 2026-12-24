import asyncio
import base64
from types import SimpleNamespace

import pytest
from sarvamai.core.api_error import ApiError

from app.services import sarvam, text_to_speech as tts


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


class FakeTextToSpeech:
    def __init__(self, audios=None, error=None):
        self.calls = []
        self.audios = audios if audios is not None else [b64(b"ID3-part1"), b64(b"-part2")]
        self.error = error

    async def convert(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(audios=self.audios)


@pytest.fixture
def fake_tts():
    fake = FakeTextToSpeech()
    sarvam.set_client(SimpleNamespace(text_to_speech=fake))
    yield fake
    sarvam.set_client(None)


def run(coro):
    return asyncio.run(coro)


def test_every_supported_language_has_a_speaker():
    assert set(tts.SPEAKERS) == set(sarvam.SUPPORTED_LANGUAGES)


@pytest.mark.parametrize("language", sarvam.SUPPORTED_LANGUAGES)
def test_synthesize_calls_sarvam_with_expected_arguments(fake_tts, language):
    assert run(tts.synthesize("Meet me at 6:30 PM", language)) == b"ID3-part1-part2"
    assert fake_tts.calls == [
        {
            "text": "Meet me at 6:30 PM",
            "language_code": language,
            "speaker": tts.SPEAKERS[language],
            "model": "bulbul:v4-flash",
            "output_audio_codec": "mp3",
            "enable_preprocessing": True,
        }
    ]


@pytest.mark.parametrize("text", ["", "  ", "\n"])
def test_empty_text_returns_empty_bytes_without_call(fake_tts, text):
    assert run(tts.synthesize(text, "te-IN")) == b""
    assert fake_tts.calls == []


def test_text_at_limit_is_accepted(fake_tts):
    run(tts.synthesize("a" * tts.MAX_TEXT_LENGTH, "en-IN"))
    assert len(fake_tts.calls) == 1


def test_text_over_limit_is_rejected(fake_tts):
    with pytest.raises(tts.TextTooLongError):
        run(tts.synthesize("a" * (tts.MAX_TEXT_LENGTH + 1), "en-IN"))
    assert fake_tts.calls == []


def test_unsupported_language_is_rejected(fake_tts):
    with pytest.raises(sarvam.UnsupportedLanguageError):
        run(tts.synthesize("Hello", "ta-IN"))
    assert fake_tts.calls == []


def test_bad_base64_raises_provider_error(fake_tts):
    fake_tts.audios = ["not base64!!"]
    with pytest.raises(sarvam.ProviderError, match="could not be decoded"):
        run(tts.synthesize("Hello", "en-IN"))


@pytest.mark.parametrize("audios", [[], [""], None])
def test_empty_audio_raises_provider_error(fake_tts, audios):
    fake_tts.audios = audios
    with pytest.raises(sarvam.ProviderError, match="no audio"):
        run(tts.synthesize("Hello", "en-IN"))


def test_api_error_becomes_provider_error(fake_tts):
    fake_tts.error = ApiError(status_code=400, body={"error": {"message": "Invalid speaker"}})
    with pytest.raises(sarvam.ProviderError) as info:
        run(tts.synthesize("Hello", "hi-IN"))
    assert info.value.status_code == 400
    assert info.value.message == "Invalid speaker"
    assert len(fake_tts.calls) == 1
