"""The milestone 4 check: read the four SAMPLE photos with the real model.

Run from the backend folder, after `aws login`:
    $env:BEDROCK_MODEL_ID = "global.amazon.nova-2-lite-v1:0"
    python scripts/check_agent.py

Or with the backup, Google Gemini (the key is in GEMINI_API_KEY):
    $env:PHOTO_MODEL = "gemini"; $env:GEMINI_MODEL_ID = "gemini-3.1-flash-lite"
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.documents import SAMPLE_DOCUMENTS, SAMPLES_DIR, ReaderUnavailable, UnreadablePhoto, make_photo_reader

EXPECTED = {**{k: d["fields"] for k, d in SAMPLE_DOCUMENTS.items()}, "sample-blurry": "unreadable"}


def main() -> int:
    reader = make_photo_reader(get_settings())
    if not reader.uses_ai:
        print("Set BEDROCK_MODEL_ID, or PHOTO_MODEL and GEMINI_MODEL_ID, first. See the top of this file.")
        return 1

    def read(name):
        try:
            return reader.read((SAMPLES_DIR / f"{name}.png").read_bytes(), date.today())["fields"]
        except UnreadablePhoto:
            return "unreadable"
        except ReaderUnavailable:
            return "the model could not be reached (for Bedrock, run check_bedrock.py to see why)"

    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(EXPECTED, pool.map(read, EXPECTED)))
    ok = True
    for name, expected in EXPECTED.items():
        same = results[name] == expected
        ok &= same
        print("OK  " if same else "FAIL", name, "->", results[name])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
