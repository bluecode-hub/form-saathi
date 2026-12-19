"""The extra schemes that are only for reading."""

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.browse import STATES_HI, read_file
from app.config import get_settings
from app.main import app
from app.schemes import JsonSchemeStore

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from pick_browse_schemes import category, points, squashed, within  # noqa: E402
from translate_browse_schemes import Hindi, numbers, problem  # noqa: E402

client = TestClient(app)
SCHEMES = read_file()


def test_between_100_and_200_student_and_old_age_schemes():
    assert 100 <= len(SCHEMES) <= 200
    assert {s.category for s in SCHEMES} == {"student", "old_age"}


def test_ids_are_unique_and_never_those_of_the_main_schemes():
    ids = [s.id for s in SCHEMES]
    main = {s.id for s in JsonSchemeStore(get_settings().schemes_file).list()}
    assert len(ids) == len(set(ids)) and not set(ids) & main


def test_every_state_has_a_hindi_name():
    assert {s.state for s in SCHEMES if s.state} <= set(STATES_HI)


def test_almost_all_are_in_hindi_and_no_number_changed():
    hindi = [s for s in SCHEMES if s.hi]
    assert len(hindi) >= 0.9 * len(SCHEMES)
    for s in hindi:
        assert problem(s.en.model_dump(), Hindi(id=s.id, **s.hi.model_dump())) is None, s.id


def test_text_is_clean():
    for s in SCHEMES:
        text = json.dumps(s.model_dump(), ensure_ascii=False)
        assert "&amp" not in text and "**" not in text and "<br" not in text, s.id


def test_list_is_small_and_details_have_the_official_link():
    r = client.get("/api/browse")
    assert len(r.content) < 80_000
    row = r.json()["schemes"][0]
    assert set(row) == {"id", "category", "state", "name"}
    full = client.get(f"/api/browse/{row['id']}").json()
    assert full["url"].startswith("https://www.myscheme.gov.in/schemes/") and full["en"]["rules"]
    assert client.get("/api/browse/nope").status_code == 404


def test_these_schemes_have_no_form():
    r = client.post("/api/forms", json={"scheme_id": SCHEMES[0].id, "profile": {}, "scheme_answers": {}})
    assert r.status_code == 404


# ---------------------------------------------------------------- picking

def row(name, categories="Education & Learning"):
    return {"scheme_name": name, "categories": categories}


@pytest.mark.parametrize("name, kind", [
    ("Old Age Pension - Goa", "old_age"), ("Mukhyamantri Vridhjan Pension Yojna", "old_age"),
    ("National Award For Senior Citizens", None), ("Post Matric Scholarship", "student"),
    ("Post Doctoral Fellowship", None), ("Scholarship for Research Faculty", None), ("Tractor Subsidy", None),
])
def test_fixed_rules_pick_the_schemes(name, kind):
    assert category(row(name)) == kind


def test_points_are_split_and_squashed_tables_left_out():
    assert points("- **First** point. | 2. Second &amp; last; ok.") == ["First point.", "Second & last", "ok."]
    assert squashed("Category Of CoursesHostellers (Yearly)Day Scholars")
    assert not squashed("BPL families get ₹2,500 per month.")
    assert within(["short", "x" * 50], 20) == (["short"], True)


# ---------------------------------------------------------------- checking the translation

EN = {"name": "Old Age Pension", "summary": "₹2,500 a month from age 60.", "benefit": ["₹2,500"], "rules": ["Age 60"]}


def hi(**changes):
    return Hindi(**{"id": "x", "name": "वृद्धावस्था पेंशन", "summary": "60 साल की उम्र से ₹2500 महीना।",
                    "benefit": ["₹2,500"], "rules": ["उम्र 60 साल"], **changes})


def test_translation_is_refused_if_anything_changed():
    assert problem(EN, hi()) is None
    assert problem(EN, hi(rules=["उम्र 65 साल"])) == "a number changed"
    assert problem(EN, hi(rules=[])) == "a point is missing"
    assert problem(EN, hi(summary="60 se 2500 rupaye mahina")) == "not in Hindi"
    assert numbers("₹1,00,000 and 5%") == ["100000", "5"]
