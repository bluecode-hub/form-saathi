"""The profile API: questions, parsing and matching."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_questions_have_both_languages():
    data = client.get("/api/questions").json()
    profile = data["profile"]
    assert 10 <= len(profile) <= 16
    for q in profile + [q for qs in data["schemes"].values() for q in qs]:
        assert q["label"]["en"] and q["label"]["hi"]


def test_student_questions_are_only_for_students():
    profile = client.get("/api/questions").json()["profile"]
    student_only = {q["id"] for q in profile if q.get("show_if") == {"is_student": "yes"}}
    assert student_only == {"college", "course", "year", "class12_year", "category", "disability"}


def test_parse_amount():
    r = client.post("/api/parse", json={"question_id": "income", "text": "ढाई लाख"}).json()
    assert r["ok"] and r["value"] == 250_000 and r["confirm"]


def test_parse_failure_explains_in_both_languages():
    r = client.post("/api/parse", json={"question_id": "income", "text": "bahut zyada"}).json()
    assert r["ok"] is False
    assert r["error"]["en"] and r["error"]["hi"]


def test_parse_scheme_question():
    r = client.post("/api/parse", json={"question_id": "csss.above_80_percentile", "text": "पता नहीं"}).json()
    assert r == {"ok": True, "value": "not_sure", "confirm": False}


def test_parse_unknown_question_is_404():
    assert client.post("/api/parse", json={"question_id": "aadhaar", "text": "x"}).status_code == 404


def test_match():
    profile = {"name": "Sunita Kumari", "is_student": "yes", "income": 240000,
               "gender": "female", "year": 1, "dob": "2006-03-10"}
    r = client.post("/api/match", json={"profile": profile}).json()
    assert r["counts"]["total"] == 8
    assert {x["scheme_id"] for x in r["results"]} == {"csss", "pragati", "ignoaps", "pms-sc", "pms-st", "pms-obc", "saksham", "swanath"}


def test_match_rejects_bad_values_without_echoing_them():
    r = client.post("/api/match", json={"profile": {"income": "lots"}})
    assert r.status_code == 422
    assert "lots" not in r.text
