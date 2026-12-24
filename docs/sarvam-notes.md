# Sarvam notes

What Vaani uses from Sarvam AI so far, through the `sarvamai` Python SDK (pinned `0.1.52`). The API key stays on the server.

## Client

| Setting | Value | Where |
|---|---|---|
| Client | one shared `AsyncSarvamAI(api_subscription_key=..., timeout=15)`, created on first use | `app/services/sarvam.py` |
| Retries | SDK built-in: 5xx, 408, 409, 429 retried twice. No extra retry loop in Vaani. | SDK |
| Errors | SDK `ApiError`, timeouts and connection errors become `ProviderError(message, status_code)`; message is at most 200 characters | `app/services/sarvam.py` |
| Languages | `te-IN`, `hi-IN`, `en-IN` (`check_language()`) | `app/services/sarvam.py` |

## Services

| Service | SDK call | Model | Parameters | Limits and behaviour |
|---|---|---|---|---|
| Translation | `client.text.translate` | `sarvam-translate:v1` | `mode="formal"`, `source_language_code`, `target_language_code` | Max 2000 characters. Empty text or same source and target returned unchanged, no call. |
| Speech-to-text | `client.speech_to_text.transcribe` | `saaras:v4` | `mode="transcribe"`, `language_code`, `input_audio_codec="wav"`, file `("utterance.wav", wav_bytes, "audio/wav")` | Input is 16 kHz mono 16-bit little-endian PCM, wrapped in a WAV header in memory. Sarvam accepts PCM only at 16 kHz. Clip must be at least 0.3 s and under 30 s (REST limit); byte count must be even. Returns the stripped transcript, or `""` if nothing was heard. |
| Text-to-speech | `client.text_to_speech.convert` | `bulbul:v4-flash` | `speaker` (below), `output_audio_codec="mp3"`, `enable_preprocessing=True` | Max 2500 characters. Empty text returns `b""`, no call. Response `audios` is a list of base64 chunks, decoded and joined; bad base64 or no audio raises `ProviderError`. |

## Voices

| Language | Speaker | Checked live |
|---|---|---|
| `te-IN` | `kavitha_te_conversation` | 2026-12-24, accepted |
| `hi-IN` | `shreya_hi_conversational` | 2026-12-24, accepted |
| `en-IN` | `simran_en_conversation` | 2026-12-24, accepted |

## Decisions

- **Translation model:** `sarvam-translate:v1`, not `mayura:v1`. In live tests mayura dropped words and changed meaning from Hindi to Telugu. On 2026-12-24, `sarvam-translate:v1` translated all six language pairs with the meaning intact.
- **Hindi gender:** translations into Hindi came out in the feminine first person (जाऊँगी) even from a masculine source. The translate API has a `speaker_gender` option that is not used yet.
- **TTS preprocessing:** `enable_preprocessing=True` so English names, numbers and times are read correctly.

## Manual live checks

These make real API calls with the key in `.env`. pytest never calls Sarvam.

| Script | Calls | What it shows |
|---|---|---|
| `python -m scripts.try_translate` | 6 | one sentence for every language pair |
| `python -m scripts.try_speech_to_text [clip.wav lang]` | 6 (or 1) | TTS at 16 kHz, then transcribe; or your own 16 kHz mono WAV |
| `python -m scripts.try_text_to_speech ["text" lang]` | 3 (or 1) | writes playable MP3s to `tts-check/` |
