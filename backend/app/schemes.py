"""Scheme data: the shape of a scheme, and where schemes are loaded from.

In local mode schemes come from a JSON file. In aws mode they come
from DynamoDB (aws.py). Both give the same Scheme objects.
"""

import json
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .config import Settings

HTTPS_URL = r"^https://\S+$"


class Text(BaseModel):
    """A piece of text in both supported languages. Both are required."""

    model_config = ConfigDict(extra="forbid")
    en: str = Field(min_length=1)
    hi: str = Field(min_length=1)


class Scheme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    category: Literal["student", "old_age"]
    short_name: Text
    name: Text
    summary: Text
    benefit: Text
    rules: list[Text] = Field(min_length=1)
    notes: list[Text] = []
    documents: list[Text] = []     # what to keep ready
    how_to_apply: Text
    last_date: date | None
    last_date_note: Text | None = None
    apply_url: str | None = Field(default=None, pattern=HTTPS_URL)
    details_url: str = Field(pattern=HTTPS_URL)
    help_url: str | None = Field(default=None, pattern=HTTPS_URL)
    help_text: Text
    checked_on: date | None      # None: from the Kaggle dataset, not checked on the official page
    form_filling: bool

    @model_validator(mode="after")
    def _needs_note_without_date(self) -> "Scheme":
        if self.last_date is None and self.last_date_note is None:
            raise ValueError(f"{self.id}: give last_date or last_date_note")
        return self

    def summary_view(self) -> dict:
        """The fields the scheme list needs."""
        return self.model_dump(
            mode="json",
            include={
                "id", "category", "short_name", "name", "summary", "benefit",
                "last_date", "last_date_note", "checked_on", "form_filling",
                "documents", "apply_url", "details_url",       # for the checklist
            },
        )


class JsonSchemeStore:
    def __init__(self, path: Path):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        schemes = [Scheme.model_validate(item) for item in raw["schemes"]]
        ids = [s.id for s in schemes]
        if len(ids) != len(set(ids)):
            raise ValueError("Scheme ids must be unique")
        self._schemes = {s.id: s for s in schemes}

    def list(self) -> list[Scheme]:
        return list(self._schemes.values())

    def get(self, scheme_id: str) -> Scheme | None:
        return self._schemes.get(scheme_id)


def make_scheme_store(settings: Settings):
    if settings.app_mode == "local":
        return JsonSchemeStore(settings.schemes_file)
    from .aws import DynamoSchemeStore

    return DynamoSchemeStore(settings.schemes_table, settings.aws_region)
