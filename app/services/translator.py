"""Text translation via Sarvam.

Uses sarvam-translate:v1. mayura:v1 dropped words and changed meaning from
Hindi to Telugu in live tests, so don't switch back to it.
"""

import logging

from app.services import sarvam

logger = logging.getLogger("app.translator")

MODEL = "sarvam-translate:v1"
MODE = "formal"
MAX_TEXT_LENGTH = 2000


class TextTooLongError(ValueError):
    """Text longer than MAX_TEXT_LENGTH characters."""


async def translate(text: str, source: str, target: str) -> str:
    """Translate text from source to target language.

    Returns the text unchanged when it is empty or the languages are the same.
    Raises UnsupportedLanguageError, TextTooLongError or ProviderError.
    """
    sarvam.check_language(source)
    sarvam.check_language(target)
    if not text.strip():
        return text
    if len(text) > MAX_TEXT_LENGTH:
        raise TextTooLongError(f"Text is {len(text)} characters; the limit is {MAX_TEXT_LENGTH}")
    if source == target:
        return text

    client = sarvam.get_client()
    try:
        response = await client.text.translate(
            input=text,
            source_language_code=source,
            target_language_code=target,
            model=MODEL,
            mode=MODE,
        )
    except Exception as error:
        provider_error = sarvam.ProviderError.from_exception(error)
        logger.warning("Translation %s -> %s failed: %s", source, target, provider_error)
        raise provider_error from error
    return response.translated_text
