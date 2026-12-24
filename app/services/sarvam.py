"""Shared Sarvam AI client (server-side only).

The SDK already retries 5xx, 408, 409 and 429 responses twice, so callers
must not add their own retry loop.
"""

from typing import Any

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from app.core.config import get_settings

SUPPORTED_LANGUAGES: tuple[str, ...] = ("te-IN", "hi-IN", "en-IN")
REQUEST_TIMEOUT_SECONDS = 15

_client: AsyncSarvamAI | None = None


class UnsupportedLanguageError(ValueError):
    """A language code outside SUPPORTED_LANGUAGES."""


class ProviderError(Exception):
    """A Sarvam call failed. Carries a short readable message and the HTTP status."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code

    def __str__(self) -> str:
        if self.status_code is None:
            return self.message
        return f"{self.message} (HTTP {self.status_code})"

    @classmethod
    def from_api_error(cls, error: ApiError) -> "ProviderError":
        return cls(_readable_message(error.body, error.status_code), error.status_code)

    @classmethod
    def from_exception(cls, error: Exception) -> "ProviderError":
        if isinstance(error, ApiError):
            return cls.from_api_error(error)
        if isinstance(error, httpx.TimeoutException):
            return cls("Sarvam did not respond in time")
        if isinstance(error, httpx.HTTPError):
            return cls("Could not reach Sarvam")
        return cls(f"Unexpected Sarvam error: {type(error).__name__}")


def _readable_message(body: Any, status_code: int | None) -> str:
    """Pull a short message out of an error body without dumping headers or payloads."""
    message = None
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            message = error.get("message")
        elif isinstance(error, str):
            message = error
        message = message or body.get("message") or body.get("detail")
    elif isinstance(body, str):
        message = body
    if not isinstance(message, str) or not message.strip():
        message = {
            400: "Sarvam rejected the request",
            401: "Sarvam API key is invalid",
            403: "Sarvam API key is not allowed to do this",
            429: "Sarvam rate limit reached",
        }.get(status_code or 0, "Sarvam request failed")
    message = " ".join(message.split())
    return message[:200]


def check_language(code: str) -> str:
    """Return the code if supported, otherwise raise UnsupportedLanguageError."""
    if code not in SUPPORTED_LANGUAGES:
        raise UnsupportedLanguageError(
            f"Unsupported language {code!r}; expected one of {', '.join(SUPPORTED_LANGUAGES)}"
        )
    return code


def get_client() -> AsyncSarvamAI:
    """Return the shared client, creating it on first use."""
    global _client
    if _client is None:
        key = get_settings().sarvam_api_key
        if not key:
            raise ProviderError("Sarvam API key is not configured")
        _client = AsyncSarvamAI(api_subscription_key=key, timeout=REQUEST_TIMEOUT_SECONDS)
    return _client


def set_client(client: Any) -> None:
    """Replace the shared client (tests use this to install a fake)."""
    global _client
    _client = client
