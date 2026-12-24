"""Text-to-speech via Sarvam. Returns MP3 bytes."""

import base64
import binascii
import logging

from app.services import sarvam

logger = logging.getLogger("app.text_to_speech")

MODEL = "bulbul:v4-flash"
OUTPUT_CODEC = "mp3"
MAX_TEXT_LENGTH = 2500

# Conversational voice per language.
SPEAKERS: dict[str, str] = {
    "te-IN": "kavitha_te_conversation",
    "hi-IN": "shreya_hi_conversational",
    "en-IN": "simran_en_conversation",
}


class TextTooLongError(ValueError):
    """Text longer than MAX_TEXT_LENGTH characters."""


def decode_audios(audios: list[str] | None) -> bytes:
    """Decode and join the base64 chunks Sarvam returns. Raises ProviderError if unusable."""
    try:
        audio = b"".join(base64.b64decode(chunk, validate=True) for chunk in audios or [])
    except (binascii.Error, TypeError, ValueError) as error:
        raise sarvam.ProviderError("Sarvam returned audio that could not be decoded") from error
    if not audio:
        raise sarvam.ProviderError("Sarvam returned no audio")
    return audio


async def synthesize(text: str, language: str) -> bytes:
    """Speak text in language. Returns MP3 bytes, or b"" for empty text.

    Raises UnsupportedLanguageError, TextTooLongError or ProviderError.
    """
    sarvam.check_language(language)
    if not text.strip():
        return b""
    if len(text) > MAX_TEXT_LENGTH:
        raise TextTooLongError(f"Text is {len(text)} characters; the limit is {MAX_TEXT_LENGTH}")

    client = sarvam.get_client()
    try:
        response = await client.text_to_speech.convert(
            text=text,
            language_code=language,
            speaker=SPEAKERS[language],
            model=MODEL,
            output_audio_codec=OUTPUT_CODEC,
            # Reads English names, numbers and times correctly.
            enable_preprocessing=True,
        )
    except Exception as error:
        provider_error = sarvam.ProviderError.from_exception(error)
        logger.warning("Speech synthesis (%s) failed: %s", language, provider_error)
        raise provider_error from error
    return decode_audios(response.audios)
