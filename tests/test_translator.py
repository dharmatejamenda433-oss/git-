import asyncio
from types import SimpleNamespace

import pytest
from sarvamai.core.api_error import ApiError

from app.services import sarvam, translator


class FakeText:
    def __init__(self, result="translated", error=None):
        self.calls = []
        self.result = result
        self.error = error

    async def translate(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(translated_text=self.result)


@pytest.fixture
def fake_text():
    text = FakeText()
    sarvam.set_client(SimpleNamespace(text=text))
    yield text
    sarvam.set_client(None)


def run(coro):
    return asyncio.run(coro)


def test_translate_calls_sarvam_with_expected_arguments(fake_text):
    fake_text.result = "నమస్కారం"
    assert run(translator.translate("नमस्ते", "hi-IN", "te-IN")) == "నమస్కారం"
    assert fake_text.calls == [
        {
            "input": "नमस्ते",
            "source_language_code": "hi-IN",
            "target_language_code": "te-IN",
            "model": "sarvam-translate:v1",
            "mode": "formal",
        }
    ]


@pytest.mark.parametrize("text", ["", "   ", "\n"])
def test_empty_text_returned_unchanged_without_call(fake_text, text):
    assert run(translator.translate(text, "en-IN", "hi-IN")) == text
    assert fake_text.calls == []


def test_same_language_returned_unchanged_without_call(fake_text):
    assert run(translator.translate("Hello", "en-IN", "en-IN")) == "Hello"
    assert fake_text.calls == []


def test_text_at_limit_is_accepted(fake_text):
    run(translator.translate("a" * translator.MAX_TEXT_LENGTH, "en-IN", "hi-IN"))
    assert len(fake_text.calls) == 1


def test_text_over_limit_is_rejected(fake_text):
    with pytest.raises(translator.TextTooLongError):
        run(translator.translate("a" * (translator.MAX_TEXT_LENGTH + 1), "en-IN", "hi-IN"))
    assert fake_text.calls == []


def test_unsupported_language_is_rejected(fake_text):
    with pytest.raises(sarvam.UnsupportedLanguageError):
        run(translator.translate("Hello", "en-IN", "ta-IN"))
    assert fake_text.calls == []


def test_api_error_becomes_provider_error(fake_text):
    fake_text.error = ApiError(status_code=429, body={"error": {"message": "Too many requests"}})
    with pytest.raises(sarvam.ProviderError) as info:
        run(translator.translate("Hello", "en-IN", "hi-IN"))
    assert info.value.status_code == 429
    assert info.value.message == "Too many requests"
    assert len(fake_text.calls) == 1  # no extra retry loop on our side


def test_missing_key_raises_provider_error():
    sarvam.set_client(None)
    with pytest.raises(sarvam.ProviderError, match="not configured"):
        run(translator.translate("Hello", "en-IN", "hi-IN"))
