"""Pick the extra schemes people can read about, from the Kaggle dataset.

    python scripts/pick_browse_schemes.py ../archive/schemes.csv

Writes data/browse_en.json. translate_browse_schemes.py then adds the Hindi.
Fixed rules choose the schemes. They are only for reading: no eligibility
check and no form. The dataset is "MyScheme India: 4670 Govt Welfare Schemes"
by elchemist on Kaggle (CC0).
"""

import csv
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "browse_en.json"
TODAY = "2026-12-18"
PER_STATE = 3                                           # student schemes from each state
ALREADY_IN_APP = {"csss-cus", "psgs-deg", "nsap-ignoaps",
                  "pmsfss", "post-st", "pm-yasasvipmsobcebcdnts", "sak-deg", "aicte-ssss"}
CLOSED_SCHEMES = {"kvpy"}                               # no longer runs
MAX_BENEFIT, MAX_RULES = 500, 700                       # characters; only whole points are kept

OLD_AGE = re.compile(r"old[ -]age|senior citizen|elderly|\baged\b|vridh|vriddh|bridhh|varishth|maan-?dhan|"
                     r"60 years|pension scheme to old", re.I)
NOT_OLD_AGE = re.compile(r"award|artist|journalist|photojournalist|patrakar|writer|litterateur|craft|widow|mahila|yogyajan|"
                         r"grant-in-aid|seafarer|ratna|children", re.I)
STUDENT = re.compile(r"scholarship|stipend|tuition|fee (?:re|con|waiver)|chhatravritt?i|post[- ]matric|pre[- ]matric", re.I)
NOT_STUDENT = re.compile(r"post[- ]?doc|faculty|professor|internship|award|afghan|ph\.? ?d|doctoral|research|"
                         r"stamps|artist|foreign|overseas|teacher|coaching|training", re.I)


def points(text: str) -> list[str]:
    """Split one long field into its separate points, without bullets or markdown."""
    text = re.sub(r"&(amp|nbsp)\b;?", lambda m: "&" if m[1] == "amp" else " ", html.unescape(html.unescape(text or "")))
    text = re.sub(r"\[([^\]]+)\]\([^)\s]*\)", r"\1", text)          # a link: keep only its words
    parts = re.split(r"\s*(?:\||;|\r?\n)\s*", text)
    parts = [re.sub(r"\*\*|__|<[^>]+>|^\s*(?:[-*•>#]+|\(?\d{1,2}[.)])\s+", "", p) for p in parts]
    return [p for p in (" ".join(p.split()).strip(" -:") for p in parts) if len(p) > 2]


def squashed(point: str) -> bool:
    """A table whose cells ran together, like 'CoursesHostellers (Yearly)Day'. Nobody could read it."""
    return (len(re.findall(r"[a-z)%][A-Z₹]|\d(?:st|nd|rd|th)[A-Z]", point)) >= 2
            or re.search(r"/-[\dA-Z₹]|[a-zI]₹|[a-z]\d{1,2},\d{3}", point) is not None)


def within(items: list[str], limit: int) -> tuple[list[str], bool]:
    """The first whole points that fit, and whether any were left out."""
    readable = [p for p in items if not squashed(p)]
    items, left_out = readable, len(readable) < len(items)
    kept, size = [], 0
    for item in items:
        if size + len(item) > limit:
            return kept, True
        kept.append(item)
        size += len(item)
    return kept, left_out


def category(row: dict) -> str | None:
    name = row["scheme_name"]
    if OLD_AGE.search(name) and not NOT_OLD_AGE.search(name):
        return "old_age"
    if "Education" in row["categories"] and STUDENT.search(name) and not NOT_STUDENT.search(name):
        return "student"
    return None


def usable(row: dict) -> bool:
    closes = row["scheme_close_date"].strip()
    return (row["beneficiary_type"] in ("Individual", "Family")
            and row["slug"] not in ALREADY_IN_APP | CLOSED_SCHEMES
            and not (closes and closes < TODAY)
            and re.fullmatch(r"https://www\.myscheme\.gov\.in/schemes/[a-z0-9-]+", row["source_url"]) is not None)


def convert(row: dict, kind: str) -> dict | None:
    benefit, b_more = within(points(row["benefits"]), MAX_BENEFIT)
    rules, r_more = within(points(row["eligibility"]), MAX_RULES)
    summary = " ".join(html.unescape(row["brief_description"]).split())
    if not benefit or not rules or not summary.endswith((".", "।", "!")):
        return None                                     # too long to shorten safely, or cut off
    state = row["state"].strip()
    return {"id": row["slug"], "category": kind, "state": "" if row["level"] == "Central" or state == "None" else state,
            "name": " ".join(html.unescape(row["scheme_name"]).split()), "summary": summary,
            "benefit": benefit, "rules": rules, "more": b_more or r_more, "url": row["source_url"]}


def main(path: str) -> None:
    csv.field_size_limit(10**9)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if usable(r)]
    found = [s for r in rows if (kind := category(r)) and (s := convert(r, kind))]
    # The most general state schemes first: shorter names are usually the main ones.
    found.sort(key=lambda s: (s["category"], s["state"], len(s["name"]), s["id"]))
    picked, per_state, names = [], Counter(), set()
    for s in found:
        key = (s["name"].lower(), s["state"])
        if key in names or (s["category"] == "student" and s["state"] and per_state[s["state"]] >= PER_STATE):
            continue
        names.add(key)
        per_state[s["state"]] += s["category"] == "student"
        picked.append(s)
    OUT.write_text(json.dumps(picked, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(picked), "schemes:", dict(Counter(s["category"] for s in picked)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
