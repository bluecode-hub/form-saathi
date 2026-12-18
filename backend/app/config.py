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
PHOTO_MODELS = ("bedrock", "gemini")


@dataclass(frozen=True)
class Settings:
    app_mode: str
    schemes_file: Path
    cors_origins: tuple[str, ...]
    photo_model: str               # who reads photos: "bedrock", or "gemini" as the backup
    bedrock_model_id: str | None   # not set: only the SAMPLE photos can be read
    gemini_model_id: str | None
    gemini_key_parameter: str | None   # on AWS: the name of the saved key, never the key itself
    aws_region: str
    schemes_table: str             # these three are used only in aws mode
    forms_table: str
    uploads_bucket: str


def get_settings() -> Settings:
    mode = os.environ.get("APP_MODE", "local").strip().lower()
    if mode not in VALID_MODES:
        raise ValueError(f"APP_MODE must be one of {VALID_MODES}, got {mode!r}")

    schemes_file = Path(
        os.environ.get("SCHEMES_FILE", BACKEND_DIR / "data" / "schemes.json")
    )
    origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
    cors_origins = tuple(o.strip() for o in origins.split(",") if o.strip())

    photo_model = os.environ.get("PHOTO_MODEL", "").strip().lower() or "bedrock"
    if photo_model not in PHOTO_MODELS:
        raise ValueError(f"PHOTO_MODEL must be one of {PHOTO_MODELS}, got {photo_model!r}")
    gemini_model_id = os.environ.get("GEMINI_MODEL_ID", "").strip() or None
    if photo_model == "gemini" and not gemini_model_id:
        raise ValueError("PHOTO_MODEL=gemini also needs: GEMINI_MODEL_ID")

    names = {k: os.environ.get(k, "") for k in ("SCHEMES_TABLE", "FORMS_TABLE", "UPLOADS_BUCKET")}
    missing = [k for k, v in names.items() if not v]
    if mode == "aws" and missing:
        raise ValueError(f"aws mode also needs: {', '.join(missing)}")

    return Settings(
        app_mode=mode,
        schemes_file=schemes_file,
        cors_origins=cors_origins,
        bedrock_model_id=os.environ.get("BEDROCK_MODEL_ID", "").strip() or None,
        photo_model=photo_model,
        gemini_model_id=gemini_model_id,
        gemini_key_parameter=os.environ.get("GEMINI_KEY_PARAMETER", "").strip() or None,
        aws_region=os.environ.get("AWS_REGION", "ap-south-1"),
        schemes_table=names["SCHEMES_TABLE"],
        forms_table=names["FORMS_TABLE"],
        uploads_bucket=names["UPLOADS_BUCKET"],
    )
