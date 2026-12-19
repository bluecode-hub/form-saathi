"""Matching the extra schemes with fixed rules written from their "Who can apply" text."""

import json
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.browse import STATES_HI, read_file
from app.main import app
from app.more_rules import NOT_MATCHED, RULES, match_more
from app.pincode import _THREE, _TWO, states_of

SCHEMES = {s.id: s for s in read_file()}
TODAY = date(2026, 12, 19)
STUDENT = {"dob": "2007-03-10", "gender": "female", "income": 250000, "bpl": "no", "is_student": "yes",
           "year": 1, "category": "sc", "disability": "no", "pin": "800001"}
OLDER = {"dob": "1955-01-01", "gender": "male", "income": 60000, "bpl": "yes", "is_student": "no", "pin": "800001"}


def found(profile, **changes):
    r = match_more(list(SCHEMES.values()), {**profile, **changes}, TODAY)
    return {m["id"]: m for m in r["results"]}


def test_every_scheme_has_a_rule_or_a_reason_not_to():
    assert set(RULES) | NOT_MATCHED == set(SCHEMES) and not set(RULES) & NOT_MATCHED


@pytest.mark.parametrize("sid", sorted(RULES))
def test_the_rule_agrees_with_the_text(sid):
    """The numbers in a rule must be in the scheme's own text, so a typing mistake cannot slip in."""
    r, en = RULES[sid], SCHEMES[sid].en
    text = " ".join([en.name, en.summary, *en.rules]).lower()
    numbers = {int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\d|\d", text)}
    numbers |= {int(float(n) * 100_000) for n in re.findall(r"(\d+(?:\.\d+)?) lakh", text)}
    if r.income:
        assert r.income in numbers or r.income / 12 in numbers, "income"
    ages = [a for a in (r.age if isinstance(r.age, tuple) else (r.age,)) if a]
    words = {55: "fifty-five"}
    old = re.search(r"senior citizen|old people|old age", text)
    for a in ages:
        assert a in numbers or words.get(a, "-") in text or (a == 60 and old), "age"
    if r.max_age:
        assert r.max_age in numbers or r.max_age + 1 in numbers, "max age"
    if r.bpl or r.bpl_or_income:
        assert "bpl" in text or "poverty line" in text
    if r.gender:
        assert re.search(r"girl|female|women", text)
    if r.disability:
        assert re.search(r"disab|handicap|abled|pwd,? act", text)
    for c in r.cat:
        assert re.search({"sc": r"scheduled? caste|\bsc\b", "st": r"scheduled? tribe|\bst\b",
                          "obc": r"backward class|\bobcs?\b", "ebc": r"\bebc\b", "dnt": r"\bdnt\b|de-?notified|nomadic",
                          "general": "general|open"}[c], text), c
    assert all(i < len(en.rules) for i in r.ask) and set(r.states) <= set(STATES_HI)
    hindi = SCHEMES[sid].hi
    assert hindi is None or len(hindi.rules) == len(en.rules)


def test_state_comes_from_the_pin_code():
    assert states_of("800001") == ("Bihar",) and states_of("403001") == ("Goa",) and states_of("834001") == ("Jharkhand",)
    assert set(states_of("605001")) == {"Tamil Nadu", "Puducherry"}        # a shared postal area
    assert states_of("") == states_of(None) == states_of("990001") == states_of("12") == ()
    assert set(_TWO.values()) | {s for t in _THREE.values() for s in t} == set(STATES_HI)


def test_only_schemes_from_the_persons_state_or_all_of_india():
    for m in found(STUDENT).values():
        assert m["state"] is None or m["state"]["en"] == "Bihar"
    assert "pmsscstb" in found(STUDENT) and "pmsscstb" not in found(STUDENT, pin="110001")


def test_no_pin_means_state_schemes_wait():
    r = match_more(list(SCHEMES.values()), {**STUDENT, "pin": None}, TODAY)
    assert r["needs_pin"] > 5 and all(m["state"] is None for m in r["results"])


def test_a_shared_pin_area_is_never_a_sure_match():
    m = found(OLDER, pin="605001")["hiai"]
    assert m["status"] == "may_match" and m["checks"][0]["status"] == "unknown"


@pytest.mark.parametrize("sid, base, edge, over", [
    ("pmsscstb", STUDENT, {"income": 300000}, {"income": 300001}),
    ("pmsscstb", STUDENT, {"category": "st"}, {"category": "obc"}),
    ("ignoapsb", OLDER, {"dob": "1966-12-19"}, {"dob": "1966-12-20"}),
    ("ignoapsb", OLDER, {"bpl": "not_sure"}, {"bpl": "no"}),
    ("oaa", {**OLDER, "pin": "110001"}, {"income": 99999}, {"income": 100000}),       # "less than"
    ("oapc", {**OLDER, "pin": "160017"}, {"income": 150000}, {"income": 150001}),
    ("isss-oap", {**OLDER, "pin": "190001", "bpl": "no", "dob": "1970-01-01"}, {"gender": "female"}, {"gender": "male"}),
    ("cbtfw60ya-p", {**OLDER, "pin": "141001"}, {"gender": "female"}, {"gender": "male"}),
    ("ssduk", {**STUDENT, "pin": "248001"}, {"disability": "yes"}, {"disability": "no"}),
    ("nsfpgs", STUDENT, {"dob": "1996-12-20"}, {"dob": "1996-12-19"}),
])
def test_limits(sid, base, edge, over):
    assert sid in found(base, **edge)
    assert sid not in found(base, **over)


def test_bpl_or_income_either_is_enough():
    uk = {**OLDER, "pin": "248001"}
    assert "oap" in found(uk, bpl="yes", income=900000) and "oap" in found(uk, bpl="no", income=48000)
    assert "oap" not in found(uk, bpl="no", income=48001)


def test_a_limit_on_own_income_is_never_failed_by_family_income():
    m = found(OLDER, pin="700001", income=500000)["oapwb"]
    assert [c["status"] for c in m["checks"] if c["id"] == "income"] == ["unknown"]


def test_says_may_be_eligible_only_if_nothing_is_left():
    for base in (STUDENT, OLDER):
        for pin in ("800001", "462001", "171001", "190001", "248001", "141001", "110001"):
            for m in found(base, pin=pin).values():
                if m["status"] == "may_be_eligible":
                    assert not m["ask"] and not m["more"] and all(c["status"] == "pass" for c in m["checks"])
    assert found(OLDER, pin="462001")["ignvpy"]["status"] == "may_be_eligible"
    assert found(OLDER)["mvpy-bihar"]["status"] == "may_match"


def test_students_and_older_people_do_not_see_each_others():
    assert {m["category"] for m in found(OLDER).values()} == {"old_age"}
    assert {m["category"] for m in found(STUDENT).values() if not m["special"]} == {"student"}
    assert not any(RULES[i].level == "school" for i in found(STUDENT))


def test_match_api_and_no_promises_in_the_text():
    body = {"profile": STUDENT, "scheme_answers": {}}
    r = TestClient(app).post("/api/match", json=body).json()
    assert r["counts"]["total"] == 8 and r["more"]["checked"] == 150
    assert any(m["id"] == "pmsscstb" for m in r["more"]["results"])
    text = json.dumps(r["more"], ensure_ascii=False).lower()
    assert "you are eligible" not in text and "approved for" not in text
