"""Manual check: round-trip a short WAV through Sarvam speech-to-text with the real key.

Not collected by pytest. Uses SARVAM_API_KEY from .env.

    python -m scripts.try_speech_to_text                 # synthesise a clip per language, then transcribe it
    python -m scripts.try_speech_to_text clip.wav te-IN  # transcribe your own 16 kHz mono 16-bit WAV

Without arguments it makes 6 real API calls: text-to-speech at 16 kHz to get
a WAV, then app.services.speech_to_text.transcribe on its PCM.
"""

import asyncio
import base64
import io
import sys
import wave

from app.services import sarvam
from app.services.speech_to_text import AudioError, transcribe

SENTENCES = {
    "en-IN": "Please meet me at the bus stand tomorrow morning.",
    "hi-IN": "कृपया कल सुबह मुझसे बस स्टैंड पर मिलिए।",
    "te-IN": "దయచేసి రేపు ఉదయం నన్ను బస్ స్టాండ్ దగ్గర కలవండి.",
}


def read_pcm(wav_bytes: bytes) -> bytes:
    with wave.open(io.BytesIO(wav_bytes)) as wav:
        shape = (wav.getframerate(), wav.getnchannels(), wav.getsampwidth())
        if shape != (16_000, 1, 2):
            raise SystemExit(f"WAV must be 16 kHz mono 16-bit, got rate/channels/width {shape}")
        return wav.readframes(wav.getnframes())


async def synthesise(text: str, language: str) -> bytes:
    response = await sarvam.get_client().text_to_speech.convert(
        text=text, language_code=language, speech_sample_rate=16_000
    )
    return base64.b64decode(response.audios[0])


async def check(pcm: bytes, language: str, expected: str | None) -> bool:
    print(f"\n{language}  ({len(pcm) / 32_000:.1f} s)")
    if expected:
        print(f"  said : {expected}")
    try:
        print(f"  heard: {await transcribe(pcm, language)!r}")
        return True
    except (AudioError, sarvam.ProviderError) as error:
        print(f"  ERROR: {error}")
        return False


async def main(argv: list[str]) -> None:
    if argv:
        path, language = argv[0], argv[1] if len(argv) > 1 else "en-IN"
        with open(path, "rb") as f:
            await check(read_pcm(f.read()), language, None)
        return

    ok = 0
    for language, text in SENTENCES.items():
        pcm = read_pcm(await synthesise(text, language))
        ok += await check(pcm, language, text)
    print(f"\n{ok}/{len(SENTENCES)} clips transcribed.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    asyncio.run(main(sys.argv[1:]))
