"""Forms filled from the profile.

A form starts with every answer the profile already has. Only what is
missing is asked. Each value remembers where it came from:
  profile   from the person's saved profile
  earlier   a scheme question they answered before, on this device
  form      answered while filling this form

Forms being filled are kept for 24 hours at most: in memory when local,
in DynamoDB on AWS (aws.py).
"""

import secrets
import string
import threading
import time
import uuid
from datetime import date

from . import eligibility
from .questions import PROFILE_BY_ID, SCHEME_QUESTIONS
from .validation import ENGLISH_ONLY_ERROR, INVALID_ERROR, clean_value, needs_english

FORM_TTL_SECONDS = 24 * 60 * 60

COMMON = ["name", "guardian_name", "dob", "gender", "mobile", "address", "pin"]
STUDENT = ["is_student", "income", "college", "course", "year", "class12_year"]

FORM_FIELDS = {
    "csss": COMMON + STUDENT + ["csss.above_80_percentile", "csss.regular_degree", "csss.other_scholarship"],
    "pragati": COMMON + STUDENT + ["pragati.aicte_approved", "pragati.lateral_entry", "pragati.girls_in_family"],
    "ignoaps": COMMON + ["bpl"],
    "pms-sc": COMMON + STUDENT + ["category"],
    "pms-st": COMMON + STUDENT + ["category"],
    "pms-obc": COMMON + STUDENT + ["category"],
    "saksham": COMMON + STUDENT + ["disability", "saksham.aicte_approved", "saksham.lateral_entry"],
    "swanath": COMMON + STUDENT + ["swanath.parent_loss", "swanath.aicte_approved", "swanath.other_scholarship"],
}


def field_question(field_id: str) -> dict:
    if "." in field_id:
        scheme_id, qid = field_id.split(".", 1)
        q = next(q for q in SCHEME_QUESTIONS[scheme_id] if q["id"] == qid)
    else:
        q = PROFILE_BY_ID[field_id]
    return {**q, "id": field_id}


def _visible(field_id: str, values: dict) -> bool:
    # Only scheme questions are hidden by earlier answers (lateral entry only in year 2).
    # A scholarship form always asks the student questions.
    if "." not in field_id:
        return True
    show_if = field_question(field_id).get("show_if")
    if not show_if:
        return True
    return all(values.get(k, {}).get("value") == v for k, v in show_if.items())


def new_form(scheme_id: str, profile: dict, scheme_answers: dict, today: date) -> dict:
    """profile: {field: {value, source, updated_at}}; scheme_answers: {question: {value, updated_at}}."""
    values, english = {}, []
    for field_id in FORM_FIELDS[scheme_id]:
        q = field_question(field_id)
        if "." in field_id:
            meta = scheme_answers.get(field_id.split(".", 1)[1])
            source = "earlier"
        else:
            meta = profile.get(field_id)
            source = "profile"
        if not isinstance(meta, dict):
            continue
        raw = meta.get("value")
        if needs_english(q["type"], raw):
            english.append(field_id)
            continue
        value = clean_value(q["type"], raw, today)
        if value is None:
            continue
        entry = {"value": value, "source": source}
        if isinstance(meta.get("source"), str):
            entry["origin"] = meta["source"][:40]
        if isinstance(meta.get("updated_at"), str):
            entry["updated_at"] = meta["updated_at"][:40]
        values[field_id] = entry
    return {
        "id": uuid.uuid4().hex,
        "scheme_id": scheme_id,
        "values": values,
        "needs_english": english,
    }


def set_answer(form: dict, field_id: str, value, today: date) -> dict | None:
    """Save one answer. Returns an error {en, hi} if it is not valid."""
    if field_id not in FORM_FIELDS[form["scheme_id"]]:
        return INVALID_ERROR
    q = field_question(field_id)
    if needs_english(q["type"], value):
        return ENGLISH_ONLY_ERROR
    clean = clean_value(q["type"], value, today)
    if clean is None:
        return INVALID_ERROR
    form["values"][field_id] = {"value": clean, "source": "form"}
    if field_id in form["needs_english"]:
        form["needs_english"].remove(field_id)
    return None


def eligibility_for(form: dict, today: date) -> dict:
    values = form["values"]
    profile = {k: v["value"] for k, v in values.items() if "." not in k}
    answers = {k.split(".", 1)[1]: v["value"] for k, v in values.items() if "." in k}
    return eligibility.evaluate(form["scheme_id"], eligibility.Profile.model_validate(profile), answers, today)


def form_view(form: dict, today: date) -> dict:
    values = form["values"]
    fields, missing = [], []
    for field_id in FORM_FIELDS[form["scheme_id"]]:
        if not _visible(field_id, values):
            continue
        q = field_question(field_id)
        item = {"id": field_id, "type": q["type"], "short": q["short"]}
        if field_id in values:
            item.update(values[field_id])
        else:
            missing.append(field_id)
            if field_id in form["needs_english"]:
                item["needs_english"] = True
        fields.append(item)
    return {
        "id": form["id"],
        "scheme_id": form["scheme_id"],
        "fields": fields,
        "missing": missing,
        "filled": len(fields) - len(missing),
        "total": len(fields),
        "eligibility": eligibility_for(form, today),
    }


def demo_reference() -> str:
    """Practice application numbers always start with DEMO-."""
    alphabet = string.ascii_uppercase + string.digits
    return "DEMO-" + "".join(secrets.choice(alphabet) for _ in range(8))


class MemoryFormStore:
    """Local mode: forms live in memory and expire after 24 hours."""

    MAX_FORMS = 1000

    def __init__(self, ttl: int = FORM_TTL_SECONDS, clock=time.time):
        self._forms: dict[str, dict] = {}
        self._ttl = ttl
        self._clock = clock
        self._lock = threading.Lock()

    def _purge(self) -> None:
        cutoff = self._clock() - self._ttl
        for fid in [k for k, f in self._forms.items() if f["created_at"] < cutoff]:
            del self._forms[fid]
        while len(self._forms) > self.MAX_FORMS:
            oldest = min(self._forms, key=lambda k: self._forms[k]["created_at"])
            del self._forms[oldest]

    def save(self, form: dict) -> None:
        with self._lock:
            if form["id"] not in self._forms:
                form["created_at"] = self._clock()
            self._forms[form["id"]] = form
            self._purge()

    def get(self, form_id: str) -> dict | None:
        with self._lock:
            self._purge()
            return self._forms.get(form_id)


def make_form_store(settings):
    if settings.app_mode == "local":
        return MemoryFormStore()
    from .aws import DynamoFormStore

    return DynamoFormStore(settings.forms_table, settings.aws_region)
