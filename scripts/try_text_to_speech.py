"""Manual check: synthesise one sentence per language with the real key and write MP3s.

Not collected by pytest. Uses SARVAM_API_KEY from .env and makes 3 real API calls.

    python -m scripts.try_text_to_speech
    python -m scripts.try_text_to_speech "Your own sentence" en-IN

Files are written to tts-check/ (git-ignored); open them in any audio player.
"""

import asyncio
import sys
from pathlib import Path

from app.services import sarvam
from app.services.text_to_speech import SPEAKERS, synthesize

OUT_DIR = Path("tts-check")

SENTENCES = {
    "en-IN": "Hi Priya, the train to Hyderabad leaves at 6:45 PM from platform 3.",
    "hi-IN": "नमस्ते राहुल, दिल्ली की ट्रेन शाम 6:45 बजे प्लेटफ़ॉर्म 3 से निकलेगी।",
    "te-IN": "నమస్కారం రవి, హైదరాబాద్ రైలు సాయంత్రం 6:45 కి ప్లాట్‌ఫారం 3 నుండి బయలుదేరుతుంది.",
}


async def speak(text: str, language: str) -> bool:
    print(f"\n{language}  voice={SPEAKERS[language]}")
    print(f"  text: {text}")
    try:
        audio = await synthesize(text, language)
    except sarvam.ProviderError as error:
        print(f"  ERROR: {error}")
        return False
    path = OUT_DIR / f"{language}.mp3"
    path.write_bytes(audio)
    print(f"  wrote {path} ({len(audio):,} bytes)")
    return True


async def main(argv: list[str]) -> None:
    OUT_DIR.mkdir(exist_ok=True)
    if argv:
        await speak(argv[0], argv[1] if len(argv) > 1 else "en-IN")
        return
    ok = 0
    for language, text in SENTENCES.items():
        ok += await speak(text, language)
    print(f"\n{ok}/{len(SENTENCES)} MP3s written to {OUT_DIR.resolve()}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    asyncio.run(main(sys.argv[1:]))
