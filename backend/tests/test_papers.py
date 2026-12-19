"""Check before you submit: papers against each other, the answers and the rules."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.agent import DocumentText, issue_date, values_from_text
from app.config import get_settings
from app.documents import SAMPLE_DOCUMENTS
from app.main import app
from app.papers import check_papers
from app.schemes import JsonSchemeStore

TODAY = date(2026, 12, 19)
STORE = JsonSchemeStore(get_settings().schemes_file)
ME = {"name": "Sunita Kumari", "guardian_name": "Ramesh Kumar", "dob": "2008-03-10", "gender": "female", "income": 250000,
      "bpl": "no", "is_student": "yes", "year": 1, "class12_year": 2026, "category": "sc", "disability": "no"}


def paper(kind, issued_on=None, **fields):
    return {"kind": kind, "fields": fields, "issued_on": issued_on}


def run(*papers, scheme="csss", profile=ME, **changes):
    return check_papers(list(papers), {**profile, **changes}, STORE.get(scheme) if scheme else None, {}, today=TODAY)


INCOME = paper("income_certificate", name="Sunita Kumari", guardian_name="Ramesh Kumar", income=250000)
MARKS = paper("marksheet", name="SUNITA  KUMARI", guardian_name="Ramesh Kumar", dob="2008-03-10")


def test_ready_only_when_everything_agrees_and_nothing_is_left():
    r = run(INCOME, MARKS)
    assert r["status"] == "ready" and r["to_fix"] == 0 and set(r["same"]) == {"name", "guardian_name", "dob", "income"}
    assert run(INCOME)["status"] == "more" and [m["kind"] for m in run(INCOME)["missing"]] == ["marksheet"]


def test_income_that_differs_from_the_answer():
    r = run(paper("income_certificate", income=180000), MARKS)
    assert r["status"] == "fix" and r["different"] == [
        {"field": "income", "said": [{"paper": None, "value": 250000}, {"paper": 0, "value": 180000}]}]


def test_similar_names_on_two_papers_are_never_the_same():
    r = run(INCOME, paper("marksheet", name="Sunita Kumar", guardian_name="Rakesh Kumar"))
    assert [d["field"] for d in r["different"]] == ["name", "guardian_name"]


def test_two_papers_are_compared_even_without_an_answer():
    r = run(INCOME, paper("marksheet", name="Sunita Kumar"), name=None)
    assert r["different"][0]["said"] == [{"paper": 0, "value": "Sunita Kumari"}, {"paper": 1, "value": "Sunita Kumar"}]


def test_a_certificate_in_the_fathers_name_is_not_a_mistake():
    r = run(paper("income_certificate", name="Ramesh Kumar", guardian_name="Mohan Lal", income=250000), MARKS)
    assert not r["different"]
    assert run(paper("marksheet", name="Ramesh Kumar"))["different"]       # but a marksheet must be the student's


def test_a_paper_can_show_that_a_rule_fails():
    r = run(paper("income_certificate", income=450001))
    assert [x["id"] for x in r["rules"]] == ["income"] and r["to_fix"] == 2
    assert run(paper("income_certificate", income=450000))["rules"] == []
    assert run(paper("category_certificate", category="st"), scheme="pms-sc")["rules"][0]["id"] == "category"


def test_rules_are_left_out_when_papers_disagree_or_the_answer_already_fails():
    assert run(paper("income_certificate", income=900000), paper("income_certificate", income=100000))["rules"] == []
    assert run(paper("income_certificate", income=900000), income=800000)["rules"] == []


def test_an_old_income_certificate_is_pointed_out_but_is_not_a_mistake():
    old = {**INCOME, "issued_on": "2025-12-18"}
    r = run(old, MARKS)
    assert r["status"] == "more" and r["old"] == [{"paper": 0, "issued_on": "2025-12-18"}] and r["to_fix"] == 0
    assert run({**INCOME, "issued_on": "2025-12-19"}, MARKS)["old"] == []


def test_not_sure_is_never_a_mismatch_and_bad_values_are_dropped():
    assert not run(paper("bpl_card", bpl="yes"), bpl="not_sure")["different"]
    r = run(paper("income_certificate", income=-5, name="1234", nonsense="x"))
    assert r["status"] == "nothing" and not r["different"]


def test_papers_the_person_may_not_have_are_not_called_missing():
    assert {m["kind"] for m in run(INCOME, scheme="pms-sc")["missing"]} == {"marksheet", "category_certificate"}
    assert "disability_certificate" not in {m["kind"] for m in run(INCOME)["missing"]}
    assert run(INCOME, scheme=None)["missing"] == []


# ---------------------------------------------------------------- reading the new kinds

def read(kind, **k):
    return values_from_text(DocumentText(readable=True, kind=kind, **k), TODAY)


@pytest.mark.parametrize("text, value", [
    ("Scheduled Caste (SC)", "sc"), ("Scheduled Tribe", "st"), ("OBC (Non-Creamy Layer)", "obc"), ("अनुसूचित जाति", "sc"),
    ("अनुसूचित जनजाति", "st"), ("Chamar", None),
])
def test_category_is_read_only_if_it_is_clear(text, value):
    assert read("category_certificate", category=text).get("category") == value


@pytest.mark.parametrize("text, value", [
    ("45%", "yes"), ("40 %", "yes"), ("39%", "no"), ("75 percent", "yes"), ("450%", None), ("severe", None), ("40% to 60%", None),
])
def test_disability_percent(text, value):
    assert read("disability_certificate", disability=text).get("disability") == value


def test_each_paper_gives_only_its_own_details():
    assert read("marksheet", category="SC", disability="50%", income="Rs 5") == {}


def test_issue_date():
    doc = DocumentText(readable=True, kind="income_certificate", issued_on="10/06/2026")
    assert issue_date(doc, TODAY) == "2026-06-10"
    assert issue_date(doc.model_copy(update={"unclear": ["issued_on"]}), TODAY) is None
    assert issue_date(doc.model_copy(update={"issued_on": "June"}), TODAY) is None


# ---------------------------------------------------------------- the API

client = TestClient(app)


def test_the_three_samples_give_two_things_to_fix():
    papers = []
    for doc_id in ("sample-income-certificate", "sample-marksheet", "sample-category-certificate"):
        r = client.post("/api/documents/check", json={"document_id": doc_id}).json()
        papers.append({"kind": r["document"]["kind"], "issued_on": r["issued_on"],
                       "fields": {f["field"]: f["document_value"] for f in r["fields"]}})
    r = client.post("/api/papers/check", json={"papers": papers, "profile": {**ME, "dob": "2005-08-15"}, "scheme_id": "csss"}).json()
    assert [d["field"] for d in r["different"]] == ["guardian_name", "income"] and r["to_fix"] == 2


def test_api_limits():
    one = {"kind": "marksheet", "fields": {"name": "Sunita Kumari"}}
    ok = lambda **b: client.post("/api/papers/check", json=b).status_code
    assert ok(papers=[one]) == 200
    assert ok(papers=[]) == ok(papers=[one] * 7) == 422
    assert ok(papers=[one], scheme_id="nope") == 404
    assert ok(papers=[one], scheme_id="csss", profile={"income": "lots"}) == 422


def test_every_sample_has_a_photo_made_for_it():
    from app.documents import SAMPLES_DIR
    assert all((SAMPLES_DIR / f"{i}.png").exists() for i in SAMPLE_DOCUMENTS)
