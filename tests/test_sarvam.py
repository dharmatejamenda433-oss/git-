import httpx
import pytest
from sarvamai.core.api_error import ApiError

from app.services import sarvam


@pytest.fixture(autouse=True)
def reset_client():
    sarvam.set_client(None)
    yield
    sarvam.set_client(None)


@pytest.mark.parametrize("code", ["te-IN", "hi-IN", "en-IN"])
def test_check_language_accepts_supported(code):
    assert sarvam.check_language(code) == code


@pytest.mark.parametrize("code", ["ta-IN", "en", "", "TE-IN"])
def test_check_language_rejects_others(code):
    with pytest.raises(sarvam.UnsupportedLanguageError):
        sarvam.check_language(code)


def test_get_client_without_key_raises():
    # conftest blanks SARVAM_API_KEY, so no real client can be built in tests.
    with pytest.raises(sarvam.ProviderError, match="not configured"):
        sarvam.get_client()


def test_set_client_installs_fake():
    fake = object()
    sarvam.set_client(fake)
    assert sarvam.get_client() is fake


def test_provider_error_from_nested_error_body():
    error = ApiError(status_code=400, body={"error": {"message": "Invalid  language\ncode", "code": "x"}})
    wrapped = sarvam.ProviderError.from_api_error(error)
    assert wrapped.status_code == 400
    assert wrapped.message == "Invalid language code"
    assert str(wrapped) == "Invalid language code (HTTP 400)"


def test_provider_error_falls_back_to_status_message():
    wrapped = sarvam.ProviderError.from_api_error(ApiError(status_code=401, body=None))
    assert wrapped.message == "Sarvam API key is invalid"
    assert wrapped.status_code == 401


def test_provider_error_truncates_long_messages():
    wrapped = sarvam.ProviderError.from_api_error(ApiError(status_code=500, body="x" * 1000))
    assert len(wrapped.message) == 200


def test_provider_error_from_timeout():
    wrapped = sarvam.ProviderError.from_exception(httpx.ReadTimeout("slow"))
    assert wrapped.status_code is None
    assert "in time" in wrapped.message
