"""Forms filled from one profile, the PDF answer sheet and the practice page.
Every person and document here is made up."""

from datetime import date
from io import BytesIO

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.forms import FORM_FIELDS, MemoryFormStore, demo_reference, new_form
from app.main import app

client = TestClient(app)
TODAY = date(2026, 12, 17)


def meta(value, source="typed"):
    return {"value": value, "source": source, "updated_at": "2026-12-17T10:00:00Z"}


FULL_PROFILE = {
    "name": meta("Sunita Kumari"),
    "guardian_name": meta("Ramesh Kumar"),
    "dob": meta("2005-08-15"),
    "gender": meta("female"),
    "mobile": meta("9876543210"),
    "address": meta("SAMPLE House 4, Gali 2, Lucknow, Uttar Pradesh"),
    "pin": meta("226001"),
    "income": meta(250000),
    "bpl": meta("no"),
    "is_student": meta("yes"),
    "college": meta("SAMPLE Institute of Technology"),
    "course": meta("B.Tech Computer Science"),
    "year": meta(1),
    "class12_year": meta(2026),
}


def create(scheme_id, profile=FULL_PROFILE, scheme_answers=None):
    r = client.post("/api/forms", json={"scheme_id": scheme_id, "profile": profile,
                                        "scheme_answers": scheme_answers or {}})
    assert r.status_code == 200, r.text
    return r.json()


def answer(form_id, field_id, value):
    r = client.put(f"/api/forms/{form_id}/answers", json={"field_id": field_id, "value": value})
    assert r.status_code == 200
    return r.json()


# ---------------------------------------------------------------- filling from the profile

def test_one_profile_fills_two_schemes_without_repeating_a_question():
    csss = create("csss")
    pragati = create("pragati")
    # Only each scheme's own questions are left. No profile question is asked twice.
    assert csss["missing"] == ["csss.above_80_percentile", "csss.regular_degree", "csss.other_scholarship"]
    assert pragati["missing"] == ["pragati.aicte_approved", "pragati.girls_in_family"]
    assert not set(csss["missing"]) & set(pragati["missing"])
    assert csss["filled"] == 13 and csss["total"] == 16


def test_profile_answer_given_in_first_form_is_not_asked_in_second():
    profile = {k: v for k, v in FULL_PROFILE.items() if k != "mobile"}
    first = create("csss", profile)
    assert "mobile" in first["missing"]
    answer(first["id"], "mobile", "9876543210")
    # The person agreed to add it to their profile, so the next form has it.
    second = create("pragati", {**profile, "mobile": meta("9876543210", "form:csss")})
    assert "mobile" not in second["missing"]


def test_every_filled_value_says_where_it_came_from():
    form = create("csss", scheme_answers={"regular_degree": {"value": "yes"}})
    by_id = {f["id"]: f for f in form["fields"]}
    assert by_id["name"]["source"] == "profile" and by_id["name"]["origin"] == "typed"
    assert by_id["csss.regular_degree"]["source"] == "earlier"
    after = answer(form["id"], "csss.above_80_percentile", "yes")["form"]
    assert {f["id"]: f for f in after["fields"]}["csss.above_80_percentile"]["source"] == "form"


def test_lateral_entry_asked_only_in_second_year():
    assert "pragati.lateral_entry" not in create("pragati")["missing"]
    second_year = create("pragati", {**FULL_PROFILE, "year": meta(2)})
    assert "pragati.lateral_entry" in second_year["missing"]


def test_class_12_year_is_asked_once_for_both_scholarships():
    profile = {k: v for k, v in FULL_PROFILE.items() if k != "class12_year"}
    form = create("csss", profile)
    assert "class12_year" in form["missing"]
    assert answer(form["id"], "class12_year", 1999)["ok"] is False
    assert answer(form["id"], "class12_year", 2025)["form"]["eligibility"]["status"] == "not_eligible"
    assert "class12_year" not in create("pragati", {**profile, "class12_year": meta(2025)})["missing"]


def test_pension_form_is_short():
    elder = {"name": meta("Kamla Devi"), "dob": meta("1958-05-20"), "bpl": meta("yes")}
    form = create("ignoaps", elder)
    assert form["total"] == len(FORM_FIELDS["ignoaps"]) == 8
    assert form["eligibility"]["status"] == "may_be_eligible"


def test_hindi_text_is_asked_again_in_english_letters():
    form = create("csss", {**FULL_PROFILE, "address": meta("गली 2, लखनऊ")})
    assert "address" in form["missing"]
    assert {f["id"]: f for f in form["fields"]}["address"]["needs_english"] is True
    r = answer(form["id"], "address", "गली 2, लखनऊ")
    assert r["ok"] is False and "English letters" in r["error"]["en"]
    assert answer(form["id"], "address", "Gali 2, Lucknow")["ok"] is True


def test_bad_values_from_the_device_are_not_used():
    form = create("csss", {**FULL_PROFILE, "income": meta("lots"), "pin": meta("12")})
    assert {"income", "pin"} <= set(form["missing"])


def test_bad_answers_are_refused():
    form = create("csss")
    assert answer(form["id"], "csss.above_80_percentile", "probably")["ok"] is False
    assert answer(form["id"], "aadhaar", "1234")["ok"] is False


def test_eligibility_updates_as_scheme_questions_are_answered():
    form = create("csss")
    assert form["eligibility"]["status"] == "may_match"
    answer(form["id"], "csss.above_80_percentile", "yes")
    answer(form["id"], "csss.regular_degree", "yes")
    done = answer(form["id"], "csss.other_scholarship", "no")["form"]
    assert done["missing"] == []
    assert done["eligibility"]["status"] == "may_be_eligible"


def test_unknown_form_and_scheme():
    assert client.get("/api/forms/nope").status_code == 404
    assert client.post("/api/forms", json={"scheme_id": "nope"}).status_code == 404


# ---------------------------------------------------------------- 24 hours

def test_forms_are_deleted_after_24_hours():
    now = [1_000_000.0]
    store = MemoryFormStore(clock=lambda: now[0])
    form = new_form("csss", FULL_PROFILE, {}, TODAY)
    store.save(form)
    now[0] += 23 * 3600
    assert store.get(form["id"]) is not None
    now[0] += 2 * 3600
    assert store.get(form["id"]) is None


# ---------------------------------------------------------------- PDF

def pdf_text(form_id):
    r = client.get(f"/api/forms/{form_id}/pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    reader = PdfReader(BytesIO(r.content))
    return " ".join(" ".join(page.extract_text().split()) for page in reader.pages)


def test_pdf_has_the_right_answers():
    form = create("csss")
    answer(form["id"], "csss.above_80_percentile", "not_sure")
    text = pdf_text(form["id"])
    assert "Sunita Kumari" in text
    assert "Ramesh Kumar" in text
    assert "15 August 2005" in text
    assert "Rs 2,50,000" in text
    assert "9876543210" in text
    assert "Not sure" in text
    assert "Not answered" in text           # regular degree is still open
    assert "NOT an official form" in text
    assert "not a government website" in text
    assert "scholarships.gov.in" in text


def test_pension_pdf_says_ask_local_office():
    form = create("ignoaps", {"name": meta("Kamla Devi"), "dob": meta("1958-05-20"), "bpl": meta("yes")})
    text = pdf_text(form["id"])
    assert "Kamla Devi" in text and "Gram Panchayat" in text


# ---------------------------------------------------------------- practice application

def test_practice_reference_starts_with_demo():
    form = create("pragati")
    r = client.post(f"/api/forms/{form['id']}/practice").json()
    assert r["demo"] is True
    assert r["reference"].startswith("DEMO-")
    assert r["message"]["en"] == "DEMO. Nothing is sent."


def test_demo_references_are_different():
    refs = {demo_reference() for _ in range(50)}
    assert len(refs) == 50 and all(x.startswith("DEMO-") for x in refs)


def test_scholarship_sheet_follows_the_portal_steps_in_order():
    text = pdf_text(create("csss")["id"])
    steps = ["Step 1. One Time Registration (OTR) and General Information",
             "Step 2. Academic Details", "Step 3. Scheme Specific Details", "Keep these ready"]
    positions = [text.index(s) for s in steps]
    assert positions == sorted(positions)
    # Answers sit under the right step.
    assert text.index("Sunita Kumari") < positions[1] < text.index("B.Tech Computer Science") < positions[2]
    assert "Aadhaar and bank details. Form Saathi never asks for these" in text


def test_every_field_appears_in_exactly_one_section():
    from app.forms import form_view, new_form
    from app.pdf import sections_for
    for scheme in FORM_FIELDS:
        view = form_view(new_form(scheme, FULL_PROFILE, {}, TODAY), TODAY)
        ids = [f["id"] for _, fields in sections_for(view) for f in fields]
        assert sorted(ids) == sorted(f["id"] for f in view["fields"])
        assert not any(title == "Other details" for title, _ in sections_for(view))


def test_pension_sheet_lists_documents_to_take():
    form = create("ignoaps", {"name": meta("Kamla Devi"), "dob": meta("1958-05-20"), "bpl": meta("yes")})
    text = pdf_text(form["id"])
    assert "Personal details" in text and "Proof of age" in text and "BPL card" in text
