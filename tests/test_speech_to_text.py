import asyncio
import io
import wave
from types import SimpleNamespace

import pytest
from sarvamai.core.api_error import ApiError

from app.services import sarvam, speech_to_text as stt


def pcm_of(seconds: float) -> bytes:
    samples = int(stt.SAMPLE_RATE * seconds)
    return b"\x01\x00" * samples


class FakeSpeechToText:
    def __init__(self, transcript="  hello there  ", error=None):
        self.calls = []
        self.transcript = transcript
        self.error = error

    async def transcribe(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(transcript=self.transcript)


@pytest.fixture
def fake_stt():
    fake = FakeSpeechToText()
    sarvam.set_client(SimpleNamespace(speech_to_text=fake))
    yield fake
    sarvam.set_client(None)


def run(coro):
    return asyncio.run(coro)


# pcm_to_wav


def test_pcm_to_wav_writes_16khz_mono_16bit_header():
    pcm = pcm_of(0.5)
    wav_bytes = stt.pcm_to_wav(pcm)
    assert wav_bytes[:4] == b"RIFF" and wav_bytes[8:12] == b"WAVE"
    with wave.open(io.BytesIO(wav_bytes)) as wav:
        assert wav.getframerate() == 16_000
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.readframes(wav.getnframes()) == pcm


# check_audio


def test_check_audio_accepts_normal_clip():
    stt.check_audio(pcm_of(2))


def test_check_audio_rejects_odd_byte_count():
    with pytest.raises(stt.AudioError, match="incomplete"):
        stt.check_audio(pcm_of(1) + b"\x00")


def test_check_audio_rejects_empty():
    with pytest.raises(stt.AudioError, match="too short"):
        stt.check_audio(b"")


def test_check_audio_boundaries():
    stt.check_audio(pcm_of(0.3))  # exactly the minimum is fine
    with pytest.raises(stt.AudioError, match="too short"):
        stt.check_audio(pcm_of(0.3)[:-2])
    stt.check_audio(pcm_of(30)[:-2])  # just under 30 s is fine
    with pytest.raises(stt.AudioError, match="Keep each turn under 30 seconds"):
        stt.check_audio(pcm_of(30))


# transcribe


def test_transcribe_sends_wav_and_strips_transcript(fake_stt):
    pcm = pcm_of(1)
    assert run(stt.transcribe(pcm, "te-IN")) == "hello there"
    [call] = fake_stt.calls
    filename, wav_bytes, content_type = call.pop("file")
    assert (filename, content_type) == ("utterance.wav", "audio/wav")
    assert wav_bytes == stt.pcm_to_wav(pcm)
    assert call == {
        "model": "saaras:v4",
        "mode": "transcribe",
        "language_code": "te-IN",
        "input_audio_codec": "wav",
    }


@pytest.mark.parametrize("transcript", ["", "   ", None])
def test_transcribe_returns_empty_when_nothing_heard(fake_stt, transcript):
    fake_stt.transcript = transcript
    assert run(stt.transcribe(pcm_of(1), "hi-IN")) == ""


def test_transcribe_rejects_bad_audio_without_calling(fake_stt):
    with pytest.raises(stt.AudioError):
        run(stt.transcribe(pcm_of(0.1), "en-IN"))
    assert fake_stt.calls == []


def test_transcribe_rejects_unsupported_language(fake_stt):
    with pytest.raises(sarvam.UnsupportedLanguageError):
        run(stt.transcribe(pcm_of(1), "ta-IN"))
    assert fake_stt.calls == []


def test_transcribe_wraps_api_error(fake_stt):
    fake_stt.error = ApiError(status_code=400, body={"error": {"message": "Audio could not be decoded"}})
    with pytest.raises(sarvam.ProviderError) as info:
        run(stt.transcribe(pcm_of(1), "en-IN"))
    assert info.value.status_code == 400
    assert info.value.message == "Audio could not be decoded"
    assert len(fake_stt.calls) == 1
