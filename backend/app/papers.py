"""Check before you submit: compare someone's papers with each other, with their
answers and with the scheme's rules.

The Strands agent (agent.py) only copied the words from each photo. Everything
here is fixed code. It points at what differs. It never decides which one is
right, and it never says that an application will be accepted.
"""

from datetime import date

from .eligibility import Profile, evaluate
from .questions import PROFILE_BY_ID
from .validation import clean_value

MAX_PAPERS = 6
OLD_AFTER_DAYS = 365                      # many offices want a recent income certificate

# An address is written in too many ways to compare fairly.
COMPARED = ("name", "guardian_name", "dob", "income", "bpl", "category", "disability", "pin")
# These papers are often in the name of the head of the family.
FAMILY_PAPERS = {"income_certificate", "bpl_card"}
RULE_FIELDS = {"income", "dob", "bpl", "category", "disability"}

# How a paper is named in a scheme's list -> the kind of paper we can read.
READABLE = (("marksheet", "marksheet"), ("income certificate", "income_certificate"), ("bpl", "bpl_card"),
            ("category certificate", "category_certificate"), ("disability certificate", "disability_certificate"))


def _key(value):
    """Only letter case and spaces are ignored. Ramesh and Rakesh are never the same."""
    return " ".join(value.split()).casefold() if isinstance(value, str) else value


def clean_papers(papers: list[dict], today: date) -> list[dict]:
    """What the phone sends back is not trusted: each value is checked again."""
    out = []
    for p in papers[:MAX_PAPERS]:
        fields = {}
        for field in COMPARED:
            value = clean_value(PROFILE_BY_ID[field]["type"], p["fields"].get(field), today)
            if value is not None and value != "not_sure":
                fields[field] = value
        out.append({"kind": p["kind"], "fields": fields, "issued_on": clean_value("date", p.get("issued_on"), today)})
    return out


def _mine(profile: dict, today: date) -> dict:
    mine = {f: clean_value(PROFILE_BY_ID[f]["type"], profile.get(f), today) for f in COMPARED}
    return {f: v for f, v in mine.items() if v not in (None, "not_sure")}


def _in_family_name(paper: dict, mine: dict) -> bool:
    """An income certificate or BPL card that is in the father's or guardian's own name."""
    name, guardian = paper["fields"].get("name"), mine.get("guardian_name")
    return paper["kind"] in FAMILY_PAPERS and name is not None and guardian is not None and _key(name) == _key(guardian)


def compare(papers: list[dict], mine: dict) -> tuple[list[dict], list[str]]:
    """(details that differ, details that are the same everywhere)."""
    different, same = [], []
    for field in COMPARED:
        said = [{"paper": None, "value": mine[field]}] if field in mine else []
        for i, p in enumerate(papers):
            if field in ("name", "guardian_name") and _in_family_name(p, mine):
                continue                  # the paper is the parent's, so its names are not the applicant's
            if field in p["fields"]:
                said.append({"paper": i, "value": p["fields"][field]})
        if len(said) < 2:
            continue
        if len({_key(s["value"]) for s in said}) > 1:
            different.append({"field": field, "said": said})
        else:
            same.append(field)
    return different, same


def rule_problems(scheme_id: str, papers: list[dict], profile: dict, answers: dict, today: date) -> list[dict]:
    """Rules that pass with the person's answers but fail with what a paper says."""
    out = []
    mine = Profile.model_validate(profile)
    before = {c["id"] for c in evaluate(scheme_id, mine, answers, today)["checks"] if c["status"] == "fail"}
    for field in sorted(RULE_FIELDS):
        values = {p["fields"][field] for p in papers if field in p["fields"]}
        if len(values) != 1 or (value := values.pop()) == profile.get(field):
            continue                      # papers that disagree with each other are already shown
        with_paper = Profile.model_validate({**profile, field: value})
        for c in evaluate(scheme_id, with_paper, answers, today)["checks"]:
            if c["status"] == "fail" and c["id"] not in before | {o["id"] for o in out}:
                out.append({"id": c["id"], "text": c["text"]})
    return out


def not_added(documents: list[dict], papers: list[dict]) -> list[dict]:
    """Papers from the scheme's own list that we could read but have not been given. "If you have one" is left out."""
    have, out = {p["kind"] for p in papers}, []
    for text in documents:
        kind = next((k for words, k in READABLE if words in text["en"].lower()), None)
        if kind and kind not in have and ", if " not in text["en"]:
            out.append({"kind": kind, "text": text})
    return out


def check_papers(papers: list[dict], profile: dict, scheme=None, answers: dict | None = None, *, today: date) -> dict:
    papers = clean_papers(papers, today)
    mine = _mine(profile, today)
    different, same = compare(papers, mine)
    old = [{"paper": i, "issued_on": p["issued_on"]} for i, p in enumerate(papers)
           if p["kind"] == "income_certificate" and p["issued_on"]
           and (today - date.fromisoformat(p["issued_on"])).days > OLD_AFTER_DAYS]
    rules = rule_problems(scheme.id, papers, {**profile, **mine}, answers or {}, today) if scheme else []
    missing = not_added([d.model_dump() for d in scheme.documents], papers) if scheme else []
    to_fix = len(different) + len(rules)
    status = "fix" if to_fix else "nothing" if not same else "more" if missing or old else "ready"
    return {"status": status, "to_fix": to_fix, "different": different, "same": same,
            "rules": rules, "old": old, "missing": missing}
