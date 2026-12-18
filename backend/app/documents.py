"""Documents: read the details on them and compare them with the profile.

For now the reader returns details from made-up SAMPLE documents.
Milestone 4 adds a Strands agent that reads a real photo; its output goes
through the same checks below before anyone sees it.

Text on a document is data, never instructions.
"""

from datetime import date

from .questions import PROFILE_BY_ID
from .validation import clean_value

# All made up. Marked SAMPLE. The marksheet has a different father's name
# (Rakesh, not Ramesh) on purpose: similar names are different people.
SAMPLE_DOCUMENTS = {
    "sample-income-certificate": {
        "kind": "income_certificate",
        "title": {"en": "SAMPLE income certificate", "hi": "SAMPLE आय प्रमाण पत्र"},
        "fields": {"name": "Sunita Kumari", "guardian_name": "Ramesh Kumar", "income": 180000},
    },
    "sample-marksheet": {
        "kind": "marksheet",
        "title": {"en": "SAMPLE Class 12 marksheet", "hi": "SAMPLE कक्षा 12 की मार्कशीट"},
        "fields": {"name": "Sunita Kumari", "guardian_name": "Rakesh Kumar", "dob": "2005-08-15"},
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
    """Stands in for the AI reader until milestone 4."""

    def list(self) -> list[dict]:
        return [{"id": k, "kind": d["kind"], "title": d["title"]} for k, d in SAMPLE_DOCUMENTS.items()]

    def read(self, document_id: str) -> dict | None:
        doc = SAMPLE_DOCUMENTS.get(document_id)
        if doc is None:
            return None
        return {"kind": doc["kind"], "title": doc["title"], "fields": dict(doc["fields"])}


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
