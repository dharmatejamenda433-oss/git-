"""Speech-to-text via Sarvam.

Input is raw 16 kHz mono 16-bit little-endian PCM from the browser. Sarvam
accepts PCM only at 16 kHz, and the REST endpoint takes clips under 30 seconds.
"""

import io
import logging
import wave

from app.services import sarvam

logger = logging.getLogger("app.speech_to_text")

SAMPLE_RATE = 16_000
CHANNELS = 1
SAMPLE_WIDTH = 2  # bytes per sample (16-bit)
BYTES_PER_SECOND = SAMPLE_RATE * CHANNELS * SAMPLE_WIDTH

MIN_SECONDS = 0.3
MAX_SECONDS = 30.0

MODEL = "saaras:v4"
MODE = "transcribe"


class AudioError(ValueError):
    """Audio the user must re-record. The message is safe to show them."""


def duration_seconds(pcm: bytes) -> float:
    return len(pcm) / BYTES_PER_SECOND


def check_audio(pcm: bytes) -> None:
    """Raise AudioError if the PCM clip cannot be sent to Sarvam."""
    if len(pcm) % SAMPLE_WIDTH:
        raise AudioError("Recording was incomplete. Please try again.")
    seconds = duration_seconds(pcm)
    if seconds < MIN_SECONDS:
        raise AudioError("Recording is too short. Hold the button while you speak.")
    if seconds >= MAX_SECONDS:
        raise AudioError("Recording is too long. Keep each turn under 30 seconds.")


def pcm_to_wav(pcm: bytes) -> bytes:
    """Wrap raw 16 kHz mono 16-bit little-endian PCM in a WAV header, in memory."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(CHANNELS)
        wav.setsampwidth(SAMPLE_WIDTH)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm)
    return buffer.getvalue()


async def transcribe(pcm: bytes, language: str) -> str:
    """Transcribe one utterance. Returns the stripped transcript, or "" if nothing was heard.

    Raises UnsupportedLanguageError, AudioError or ProviderError.
    """
    sarvam.check_language(language)
    check_audio(pcm)
    wav_bytes = pcm_to_wav(pcm)

    client = sarvam.get_client()
    try:
        response = await client.speech_to_text.transcribe(
            file=("utterance.wav", wav_bytes, "audio/wav"),
            model=MODEL,
            mode=MODE,
            language_code=language,
            input_audio_codec="wav",
        )
    except Exception as error:
        provider_error = sarvam.ProviderError.from_exception(error)
        logger.warning("Transcription (%s, %.1fs) failed: %s", language, duration_seconds(pcm), provider_error)
        raise provider_error from error
    return (response.transcript or "").strip()
