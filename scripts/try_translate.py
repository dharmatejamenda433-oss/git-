"""Manual check: translate one sentence for all six language pairs with the real key.

Not collected by pytest. Uses SARVAM_API_KEY from .env and makes 6 real API calls.

    python -m scripts.try_translate
"""

import asyncio
import itertools
import sys

from app.services import sarvam
from app.services.translator import translate

SENTENCES = {
    "en-IN": "I will reach the station by six in the evening, please wait for me.",
    "hi-IN": "मैं शाम छह बजे तक स्टेशन पहुँच जाऊँगा, कृपया मेरा इंतज़ार करना।",
    "te-IN": "నేను సాయంత్రం ఆరు గంటలకు స్టేషన్‌కు చేరుకుంటాను, దయచేసి నా కోసం వేచి ఉండండి.",
}


async def main() -> None:
    failures = 0
    for source, target in itertools.permutations(sarvam.SUPPORTED_LANGUAGES, 2):
        text = SENTENCES[source]
        print(f"\n{source} -> {target}")
        print(f"  in : {text}")
        try:
            print(f"  out: {await translate(text, source, target)}")
        except sarvam.ProviderError as error:
            failures += 1
            print(f"  ERROR: {error}")
    print(f"\n{6 - failures}/6 pairs translated.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    asyncio.run(main())
