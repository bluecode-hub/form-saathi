"""App settings, read from environment variables.

APP_MODE is the one switch between running on the laptop ("local")
and running on AWS ("aws"). The rest of the code asks this module
for what it needs and does not check the mode itself.
"""

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
VALID_MODES = ("local", "aws")


@dataclass(frozen=True)
class Settings:
    app_mode: str
    schemes_file: Path
    cors_origins: tuple[str, ...]


def get_settings() -> Settings:
    mode = os.environ.get("APP_MODE", "local").strip().lower()
    if mode not in VALID_MODES:
        raise ValueError(f"APP_MODE must be one of {VALID_MODES}, got {mode!r}")

    schemes_file = Path(
        os.environ.get("SCHEMES_FILE", BACKEND_DIR / "data" / "schemes.json")
    )
    origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
    cors_origins = tuple(o.strip() for o in origins.split(",") if o.strip())

    return Settings(app_mode=mode, schemes_file=schemes_file, cors_origins=cors_origins)
