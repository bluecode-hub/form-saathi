"""Extra schemes people can read about, from the Kaggle dataset (scripts/pick_browse_schemes.py).

They are only for reading. The data is some months old, so the app always says
to check the official page, and offers no eligibility check and no form.
"""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .config import BACKEND_DIR, Settings

BROWSE_FILE = BACKEND_DIR / "data" / "browse.json"

STATES_HI = {
    "Andaman and Nicobar Islands": "अंडमान और निकोबार", "Andhra Pradesh": "आंध्र प्रदेश",
    "Arunachal Pradesh": "अरुणाचल प्रदेश", "Assam": "असम", "Bihar": "बिहार", "Chandigarh": "चंडीगढ़",
    "Chhattisgarh": "छत्तीसगढ़", "Dadra & Nagar Haveli and Daman & Diu": "दादरा नगर हवेली और दमन दीव",
    "Delhi": "दिल्ली", "Goa": "गोवा", "Gujarat": "गुजरात", "Haryana": "हरियाणा",
    "Himachal Pradesh": "हिमाचल प्रदेश", "Jammu and Kashmir": "जम्मू और कश्मीर", "Jharkhand": "झारखंड",
    "Karnataka": "कर्नाटक", "Kerala": "केरल", "Ladakh": "लद्दाख", "Lakshadweep": "लक्षद्वीप",
    "Madhya Pradesh": "मध्य प्रदेश", "Maharashtra": "महाराष्ट्र", "Manipur": "मणिपुर", "Meghalaya": "मेघालय",
    "Mizoram": "मिज़ोरम", "Nagaland": "नागालैंड", "Odisha": "ओडिशा", "Puducherry": "पुडुचेरी",
    "Punjab": "पंजाब", "Rajasthan": "राजस्थान", "Sikkim": "सिक्किम", "Tamil Nadu": "तमिलनाडु",
    "Telangana": "तेलंगाना", "Tripura": "त्रिपुरा", "Uttar Pradesh": "उत्तर प्रदेश",
    "Uttarakhand": "उत्तराखंड", "West Bengal": "पश्चिम बंगाल",
}


class Details(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    benefit: list[str] = Field(min_length=1)
    rules: list[str] = Field(min_length=1)


class BrowseScheme(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    category: Literal["student", "old_age"]
    state: str                  # "" means all of India
    more: bool                  # some points were left out, so the official page has more
    url: str = Field(pattern=r"^https://www\.myscheme\.gov\.in/schemes/[a-z0-9-]+$")
    en: Details
    hi: Details | None          # translated by computer; None if it did not pass the checks

    def _state(self) -> dict | None:
        return {"en": self.state, "hi": STATES_HI.get(self.state, self.state)} if self.state else None

    def short_view(self) -> dict:
        """Only what the list needs, to keep it small on a slow phone."""
        return {"id": self.id, "category": self.category, "state": self._state(),
                "name": {"en": self.en.name, "hi": (self.hi or self.en).name}}

    def full_view(self) -> dict:
        return {**self.model_dump(mode="json"), "state": self._state()}


def read_file(path: Path = BROWSE_FILE) -> list[BrowseScheme]:
    return [BrowseScheme.model_validate(s) for s in json.loads(path.read_text(encoding="utf-8"))]


class JsonBrowseStore:
    def __init__(self, path: Path = BROWSE_FILE):
        self._schemes = {s.id: s for s in read_file(path)}

    def list(self) -> list[BrowseScheme]:
        return list(self._schemes.values())

    def get(self, scheme_id: str) -> BrowseScheme | None:
        return self._schemes.get(scheme_id)


def make_browse_store(settings: Settings, scheme_store):
    if settings.app_mode == "local":
        return JsonBrowseStore()
    return scheme_store.browse       # the same DynamoDB table holds both kinds
