"""Fixed eligibility rules: every limit, on both sides. Made-up people only."""

import json
from datetime import date

import pytest

from app.config import get_settings
from app.questions import SCHEME_QUESTIONS
from app.eligibility import (
    AICTE_INCOME_LIMIT, POST_MATRIC_INCOME_LIMIT,
    CSSS_INCOME_LIMIT, PENSION_MIN_AGE, PRAGATI_INCOME_LIMIT, PRAGATI_MAX_GAP_YEARS, SESSION_YEAR, Profile, age_on,
    evaluate, match_all,
)

TODAY = date(2026, 12, 17)

STUDENT = {"is_student": "yes", "income": 240_000, "gender": "female", "year": 1, "class12_year": 2026,
           "dob": "2006-03-10", "bpl": "no"}
CSSS_ALL_YES = {"above_80_percentile": "yes", "regular_degree": "yes", "other_scholarship": "no"}
PRAGATI_ALL_YES = {"aicte_approved": "yes", "girls_in_family": 1}
ELDER = {"dob": "1958-05-20", "bpl": "yes", "is_student": "no"}


def run(scheme, profile, answers=None):
    return evaluate(scheme, Profile.model_validate(profile), answers or {}, TODAY)


def check(result, check_id):
    return next(c for c in result["checks"] if c["id"] == check_id)


# ---------------------------------------------------------------- CSSS

def test_csss_all_rules_met():
    assert run("csss", STUDENT, CSSS_ALL_YES)["status"] == "may_be_eligible"


@pytest.mark.parametrize("income, status", [
    (CSSS_INCOME_LIMIT, "may_be_eligible"),       # Rs 4,50,000 is allowed
    (CSSS_INCOME_LIMIT + 1, "not_eligible"),
    (0, "may_be_eligible"),
])
def test_csss_income_limit(income, status):
    assert run("csss", {**STUDENT, "income": income}, CSSS_ALL_YES)["status"] == status


def test_csss_needs_a_student():
    r = run("csss", {**STUDENT, "is_student": "no"}, CSSS_ALL_YES)
    assert r["status"] == "not_eligible"
    assert check(r, "student")["status"] == "fail"


@pytest.mark.parametrize("field, bad", [
    ("above_80_percentile", "no"),
    ("regular_degree", "no"),
])
def test_csss_each_scheme_question_can_fail(field, bad):
    assert run("csss", STUDENT, {**CSSS_ALL_YES, field: bad})["status"] == "not_eligible"


def test_csss_other_scholarship_means_check_not_no():
    """A welfare scholarship may be allowed from 2026-27, a merit one is not."""
    r = run("csss", STUDENT, {**CSSS_ALL_YES, "other_scholarship": "yes"})
    assert r["status"] == "may_match"
    assert r["questions_left"] == 0 and r["missing"] == []     # nothing left to ask
    assert "help desk" in check(r, "other_scholarship")["text"]["en"]


@pytest.mark.parametrize("year, status", [(1, "may_be_eligible"), (2, "not_eligible"), (5, "not_eligible"),
                                          (None, "may_match")])
def test_csss_new_applications_only_in_first_year(year, status):
    r = run("csss", {**STUDENT, "year": year}, CSSS_ALL_YES)
    assert r["status"] == status
    if status == "not_eligible":
        assert "renew" in check(r, "year")["text"]["en"]


@pytest.mark.parametrize("passed, status", [(2026, "may_be_eligible"), (2025, "not_eligible"),
                                            (2023, "not_eligible"), (None, "may_match")])
def test_csss_no_gap_after_class_12(passed, status):
    assert run("csss", {**STUDENT, "class12_year": passed}, CSSS_ALL_YES)["status"] == status


def test_csss_not_sure_percentile_is_not_a_no():
    r = run("csss", STUDENT, {**CSSS_ALL_YES, "above_80_percentile": "not_sure"})
    assert r["status"] == "may_match"
    assert "not 80% marks" in check(r, "percentile")["text"]["en"]


def test_csss_before_scheme_questions_only_may_match():
    r = run("csss", STUDENT)
    assert r["status"] == "may_match"
    assert r["questions_left"] == 3
    assert set(r["missing"]) == {"csss.above_80_percentile", "csss.regular_degree", "csss.other_scholarship"}


# ---------------------------------------------------------------- Pragati

def test_pragati_all_rules_met():
    assert run("pragati", STUDENT, PRAGATI_ALL_YES)["status"] == "may_be_eligible"


@pytest.mark.parametrize("income, status", [
    (PRAGATI_INCOME_LIMIT, "may_be_eligible"),    # Rs 8,00,000 is allowed
    (PRAGATI_INCOME_LIMIT + 1, "not_eligible"),
])
def test_pragati_income_limit(income, status):
    assert run("pragati", {**STUDENT, "income": income}, PRAGATI_ALL_YES)["status"] == status


@pytest.mark.parametrize("gender, status", [("female", "may_be_eligible"), ("male", "not_eligible"),
                                            ("other", "not_eligible")])
def test_pragati_only_for_girls(gender, status):
    assert run("pragati", {**STUDENT, "gender": gender}, PRAGATI_ALL_YES)["status"] == status


@pytest.mark.parametrize("year, lateral, status", [
    (1, None, "may_be_eligible"),
    (2, "yes", "may_be_eligible"),
    (2, "no", "not_eligible"),
    (2, None, "may_match"),
    (2, "not_sure", "may_match"),
    (3, None, "not_eligible"),
    (4, "yes", "not_eligible"),
])
def test_pragati_year_and_lateral_entry(year, lateral, status):
    answers = {**PRAGATI_ALL_YES, "lateral_entry": lateral}
    assert run("pragati", {**STUDENT, "year": year}, answers)["status"] == status


@pytest.mark.parametrize("passed, status", [(2026, "may_be_eligible"), (2024, "may_be_eligible"),
                                            (2023, "not_eligible"), (None, "may_match")])
def test_pragati_gap_of_at_most_two_years(passed, status):
    assert run("pragati", {**STUDENT, "class12_year": passed}, PRAGATI_ALL_YES)["status"] == status


@pytest.mark.parametrize("girls, status", [(1, "may_be_eligible"), (2, "may_be_eligible"), (3, "not_eligible")])
def test_pragati_at_most_two_girls(girls, status):
    r = run("pragati", STUDENT, {**PRAGATI_ALL_YES, "girls_in_family": girls})
    assert r["status"] == status


def test_pragati_aicte_no_fails():
    r = run("pragati", STUDENT, {**PRAGATI_ALL_YES, "aicte_approved": "no"})
    assert r["status"] == "not_eligible"


# ---------------------------------------------------------------- Old age pension

def test_age_counts_birthdays_correctly():
    assert age_on(date(1966, 12, 17), TODAY) == 60
    assert age_on(date(1966, 12, 18), TODAY) == 59


@pytest.mark.parametrize("dob, status", [
    ("1966-12-17", "may_be_eligible"),   # 60 today
    ("1966-12-18", "not_eligible"),      # 60 tomorrow
    ("1940-01-01", "may_be_eligible"),
])
def test_pension_age_limit(dob, status):
    assert run("ignoaps", {**ELDER, "dob": dob})["status"] == status


def test_pension_mentions_higher_amount_from_80():
    r = run("ignoaps", {**ELDER, "dob": "1940-01-01"})
    assert "Rs 500" in check(r, "age")["text"]["en"]


@pytest.mark.parametrize("bpl, status", [
    ("yes", "may_be_eligible"), ("no", "not_eligible"), ("not_sure", "may_match"), (None, "may_match"),
])
def test_pension_needs_bpl(bpl, status):
    assert run("ignoaps", {**ELDER, "bpl": bpl})["status"] == status


def test_pension_without_dob_may_match():
    r = run("ignoaps", {"bpl": "yes"})
    assert r["status"] == "may_match" and r["missing"] == ["dob"]


# ---------------------------------------------------------------- all schemes together

def test_student_profile_matches_all_three():
    out = match_all(["csss", "pragati", "ignoaps"], STUDENT, {}, TODAY)
    status = {r["scheme_id"]: r["status"] for r in out["results"]}
    assert status == {"csss": "may_match", "pragati": "may_match", "ignoaps": "not_eligible"}
    assert out["counts"] == {"may_be_eligible": 0, "may_match": 2, "not_eligible": 1, "total": 3}


def test_warns_that_only_one_of_the_two_scholarships_is_possible():
    ids = ["csss", "pragati", "ignoaps"]
    assert "only one" in match_all(ids, STUDENT, {}, TODAY)["only_one"]["en"]
    assert match_all(ids, {**STUDENT, "gender": "male"}, {}, TODAY)["only_one"] is None
    assert match_all(ids, {**STUDENT, "class12_year": 2025}, {}, TODAY)["only_one"] is None   # only Pragati
    assert match_all(ids, ELDER, {}, TODAY)["only_one"] is None


def test_empty_profile_never_says_eligible():
    out = match_all(["csss", "pragati", "ignoaps"], {}, {}, TODAY)
    assert out["counts"]["may_be_eligible"] == 0


def test_wording_never_promises_approval():
    profiles = [STUDENT, ELDER, {}]
    for p in profiles:
        out = match_all(["csss", "pragati", "ignoaps"], p,
                        {"csss": CSSS_ALL_YES, "pragati": PRAGATI_ALL_YES}, TODAY)
        text = json.dumps(out, ensure_ascii=False).lower()
        assert "you are eligible" not in text
        assert "approved" not in text.replace("aicte-approved", "")


def test_limits_match_the_scheme_text():
    """The numbers in the rules must be the same as the ones people read."""
    raw = json.loads(get_settings().schemes_file.read_text(encoding="utf-8"))
    rules = {s["id"]: " ".join(r["en"] for r in s["rules"]) for s in raw["schemes"]}
    assert "4,50,000" in rules["csss"] and CSSS_INCOME_LIMIT == 450_000
    assert "8,00,000" in rules["pragati"] and PRAGATI_INCOME_LIMIT == 800_000
    assert "2026" in rules["csss"] and SESSION_YEAR == 2026
    assert "At most 2 years" in rules["pragati"] and PRAGATI_MAX_GAP_YEARS == 2
    assert "60" in rules["ignoaps"] and PENSION_MIN_AGE == 60
    assert all("2,50,000" in rules[s] for s in ("pms-sc", "pms-st", "pms-obc")) and POST_MATRIC_INCOME_LIMIT == 250_000
    assert all("8,00,000" in rules[s] for s in ("saksham", "swanath")) and AICTE_INCOME_LIMIT == 800_000


# ---------------------------------------------------------------- the five schemes from the dataset

@pytest.mark.parametrize("category, matches", [
    ("sc", {"pms-sc"}), ("st", {"pms-st"}), ("obc", {"pms-obc"}), ("ebc", {"pms-obc"}), ("dnt", {"pms-obc"}), ("general", set()),
])
def test_each_category_matches_only_its_own_scheme(category, matches):
    ids = ("pms-sc", "pms-st", "pms-obc")
    assert {s for s in ids if run(s, {**STUDENT, "category": category})["status"] == "may_be_eligible"} == matches
    assert all(run(s, {**STUDENT, "category": category})["status"] == "not_eligible" for s in set(ids) - matches)


@pytest.mark.parametrize("change, status", [
    ({"income": POST_MATRIC_INCOME_LIMIT}, "may_be_eligible"), ({"income": POST_MATRIC_INCOME_LIMIT + 1}, "not_eligible"),
    ({"category": None}, "may_match"), ({"is_student": "no"}, "not_eligible"),
])
def test_post_matric_rules(change, status):
    assert run("pms-sc", {**STUDENT, "category": "sc", **change})["status"] == status


@pytest.mark.parametrize("change, answers, status", [
    ({}, {}, "may_be_eligible"),
    ({"disability": "no"}, {}, "not_eligible"), ({"disability": "not_sure"}, {}, "may_match"), ({"disability": None}, {}, "may_match"),
    ({"income": AICTE_INCOME_LIMIT}, {}, "may_be_eligible"), ({"income": AICTE_INCOME_LIMIT + 1}, {}, "not_eligible"),
    ({"year": 2}, {"lateral_entry": "yes"}, "may_be_eligible"), ({"year": 2}, {"lateral_entry": "no"}, "not_eligible"),
    ({"year": 2}, {}, "may_match"), ({"year": 3}, {}, "not_eligible"), ({}, {"aicte_approved": "no"}, "not_eligible"),
])
def test_saksham_rules(change, answers, status):
    assert run("saksham", {**STUDENT, "disability": "yes", **change}, {"aicte_approved": "yes", **answers})["status"] == status


@pytest.mark.parametrize("change, answers, status", [
    ({}, {}, "may_be_eligible"), ({"year": 4}, {}, "may_be_eligible"),
    ({}, {"parent_loss": "no"}, "not_eligible"), ({}, {"parent_loss": None}, "may_match"), ({}, {"parent_loss": "not_sure"}, "may_match"),
    ({}, {"other_scholarship": "yes"}, "not_eligible"), ({}, {"aicte_approved": "no"}, "not_eligible"),
    ({"income": AICTE_INCOME_LIMIT + 1}, {}, "not_eligible"),
])
def test_swanath_rules(change, answers, status):
    ok = {"parent_loss": "yes", "aicte_approved": "yes", "other_scholarship": "no"}
    assert run("swanath", {**STUDENT, **change}, {**ok, **answers})["status"] == status


def test_questions_with_the_same_id_are_the_same_question():
    """The app reuses an answer for every scheme that asks the same id."""
    seen = {}
    for questions in SCHEME_QUESTIONS.values():
        for q in questions:
            assert seen.setdefault(q["id"], q) == q
