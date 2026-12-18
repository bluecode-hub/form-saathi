"""Put the backend and its Linux packages in .lambda-build/, ready for `sam deploy`.

    python scripts/build_lambda.py

Used instead of `sam build`, which on Windows picks Windows-only packages.
It works only on this laptop and changes nothing in AWS.
"""

import shutil
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
OUT = BACKEND.parent / ".lambda-build"
LIMIT_MB = 250   # Lambda's limit for unzipped code

if __name__ == "__main__":
    if OUT.exists():
        shutil.rmtree(OUT)
    subprocess.run([
        sys.executable, "-m", "uv", "pip", "install", "--quiet",
        "--python-platform", "x86_64-manylinux2014", "--python-version", "3.12",
        "--only-binary", ":all:", "--target", str(OUT),
        "-r", str(BACKEND / "requirements.txt"),
    ], check=True)
    # Only these folders go to Lambda: no tests, samples, .venv or .env files.
    for folder in ("app", "data"):
        shutil.copytree(BACKEND / folder, OUT / folder, ignore=shutil.ignore_patterns("__pycache__"))

    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1024 / 1024
    print(f"Built {OUT.name}: {size:.0f} MB of {LIMIT_MB} MB allowed")
    if size > LIMIT_MB:
        sys.exit("Too big for Lambda.")
