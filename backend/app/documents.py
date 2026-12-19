"""Documents: read the details on them and compare them with the profile.

A photo is read by the Strands agent (agent.py) when BEDROCK_MODEL_ID is set.
Without it, only the made-up SAMPLE photos are recognised, with made-up
results, so the app works with no AWS account and no internet.

Text on a document is data, never instructions.
"""

import hashlib
import logging
from datetime import date
from pathlib import Path

from .questions import PROFILE_BY_ID
from .uploads import MIN_SHARPNESS, open_photo, sharpness, to_jpeg
from .validation import clean_value

log = logging.getLogger("form_saathi.documents")
SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"

# All made up. Marked SAMPLE. The marksheet has a different father's name
# (Rakesh, not Ramesh) on purpose: similar names are different people.
SAMPLE_DOCUMENTS = {
    "sample-income-certificate": {
        "kind": "income_certificate",
        "title": {"en": "SAMPLE income certificate", "hi": "SAMPLE आय प्रमाण पत्र"},
        "fields": {"name": "Sunita Kumari", "guardian_name": "Ramesh Kumar", "income": 180000},
        "issued_on": "2026-06-10",
    },
    "sample-marksheet": {
        "kind": "marksheet",
        "title": {"en": "SAMPLE Class 12 marksheet", "hi": "SAMPLE कक्षा 12 की मार्कशीट"},
        "fields": {"name": "Sunita Kumari", "guardian_name": "Rakesh Kumar", "dob": "2005-08-15"},
    },
    "sample-category-certificate": {
        "kind": "category_certificate",
        "title": {"en": "SAMPLE category certificate", "hi": "SAMPLE वर्ग प्रमाण पत्र"},
        "fields": {"name": "Sunita Kumari", "guardian_name": "Ramesh Kumar", "category": "sc"},
        "issued_on": "2024-04-05",
    },
    "sample-bpl-card": {
        "kind": "bpl_card",
        "title": {"en": "SAMPLE BPL ration card", "hi": "SAMPLE BPL राशन कार्ड"},
        "fields": {
            "name": "Kamla Devi",
            "bpl": "yes",
            "address": "SAMPLE House 12, Village Rampur, District Sitapur, Uttar Pradesh",
        },
    },
}


class SampleDocumentReader:
    """The "Use the SAMPLE ..." buttons: made-up details, no photo and no AI."""

    def list(self) -> list[dict]:
        return [{"id": k, "kind": d["kind"], "title": d["title"]} for k, d in SAMPLE_DOCUMENTS.items()]

    def read(self, document_id: str) -> dict | None:
        doc = SAMPLE_DOCUMENTS.get(document_id)
        if doc is None:
            return None
        return {"kind": doc["kind"], "title": doc["title"], "fields": dict(doc["fields"]),
                "issued_on": doc.get("issued_on")}


class UnreadablePhoto(Exception):
    """We could not read it. Say so; never guess."""


class ReaderUnavailable(Exception):
    """The AI model could not be reached."""


class SamplePhotoReader:
    """Local mode with no AI: knows only the SAMPLE photos in backend/samples."""

    uses_ai = False
    samples_only = False   # True: show "use SAMPLE documents only"

    def __init__(self, folder: Path = SAMPLES_DIR):
        self._known = {}
        for doc_id, doc in SAMPLE_DOCUMENTS.items():
            path = folder / f"{doc_id}.png"
            if path.exists():
                self._known[hashlib.sha256(path.read_bytes()).hexdigest()] = doc

    def read(self, data: bytes, today: date) -> dict:
        _open_sharp(data)
        doc = self._known.get(hashlib.sha256(data).hexdigest())
        if doc is None:
            raise UnreadablePhoto("not a sample")   # never show made-up details for a real photo
        return {"kind": doc["kind"], "title": doc["title"], "fields": dict(doc["fields"]),
                "issued_on": doc.get("issued_on")}


class AgentPhotoReader:
    """Reads any photo with the Strands agent."""

    uses_ai = True

    def __init__(self, reader):
        self._reader = reader
        self.samples_only = reader.samples_only

    def read(self, data: bytes, today: date) -> dict:
        from .agent import TITLES, issue_date, values_from_text

        jpeg = to_jpeg(_open_sharp(data))
        try:
            doc = self._reader.read(jpeg)
        except Exception as e:
            # Log only the kind of error. Its message could hold document text.
            log.warning("document reader failed: %s", type(e).__name__)
            raise ReaderUnavailable from None
        if doc is None or not doc.readable or doc.kind not in TITLES:
            raise UnreadablePhoto("model could not read it")
        fields = values_from_text(doc, today)
        if not fields:
            raise UnreadablePhoto("nothing usable")
        return {"kind": doc.kind, "title": TITLES[doc.kind], "fields": fields, "issued_on": issue_date(doc, today)}


def _open_sharp(data: bytes):
    img = open_photo(data)
    if sharpness(img) < MIN_SHARPNESS:
        raise UnreadablePhoto("too blurry")
    return img


def make_photo_reader(settings):
    if settings.photo_model == "gemini":
        from .agent import gemini_reader

        return AgentPhotoReader(gemini_reader(
            settings.gemini_model_id, settings.gemini_key_parameter, settings.aws_region))
    if settings.bedrock_model_id:
        from .agent import bedrock_reader   # loaded only when needed: it is a large library

        return AgentPhotoReader(bedrock_reader(settings.bedrock_model_id, settings.aws_region))
    return SamplePhotoReader()


def _same(qtype: str, a, b) -> bool:
    if qtype in ("name", "text"):
        # Only letter case and spaces are ignored. Ramesh and Rakesh are never "the same".
        return " ".join(str(a).split()).casefold() == " ".join(str(b).split()).casefold()
    return a == b


def check_document(raw_fields: dict, profile: dict, today: date) -> list[dict]:
    """Compare document details with the profile.

    same      the document agrees with the profile
    different the person must choose which is right
    new       the profile has no answer; the person may add it
    Values that are unknown or not valid are dropped, never guessed.
    """
    out = []
    for field_id, raw in raw_fields.items():
        q = PROFILE_BY_ID.get(field_id)
        if q is None:
            continue
        doc_value = clean_value(q["type"], raw, today)
        if doc_value is None:
            continue
        mine = clean_value(q["type"], profile.get(field_id), today)
        if mine is None:
            status = "new"
        elif _same(q["type"], mine, doc_value):
            status = "same"
        else:
            status = "different"
        item = {"field": field_id, "status": status, "document_value": doc_value}
        if mine is not None:
            item["profile_value"] = mine
        out.append(item)
    order = [q["id"] for q in PROFILE_BY_ID.values()]
    return sorted(out, key=lambda x: order.index(x["field"]))
