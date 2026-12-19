import json
import re

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.schemes import JsonSchemeStore

client = TestClient(app)
CHECKED = {"csss", "pragati", "ignoaps"}          # rules read on the official pages
FROM_DATASET = {"pms-sc", "pms-st", "pms-obc", "saksham", "swanath"}
EXPECTED_IDS = CHECKED | FROM_DATASET
DEVANAGARI = re.compile(r"[ऀ-ॿ]")


@pytest.fixture(scope="module")
def store():
    return JsonSchemeStore(get_settings().schemes_file)


def all_texts(obj):
    """Yield every {en, hi} text object inside a scheme."""
    if isinstance(obj, dict):
        if set(obj) == {"en", "hi"}:
            yield obj
        else:
            for value in obj.values():
                yield from all_texts(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from all_texts(item)


def test_all_schemes_load(store):
    assert {s.id for s in store.list()} == EXPECTED_IDS


def test_every_text_has_english_and_hindi(store):
    for scheme in store.list():
        texts = list(all_texts(scheme.model_dump(mode="json")))
        assert texts, scheme.id
        for t in texts:
            assert t["en"].strip() and t["hi"].strip()
            assert DEVANAGARI.search(t["hi"]), f"{scheme.id}: Hindi text has no Hindi: {t['hi']}"


def test_only_english_and_hindi(store):
    """No Marathi or any other language may sneak in."""
    with open(get_settings().schemes_file, encoding="utf-8") as f:
        raw = json.load(f)
    for scheme in raw["schemes"]:
        for t in all_texts(scheme):
            assert set(t) == {"en", "hi"}
    assert '"mr"' not in json.dumps(raw)


def test_checked_on_and_official_links(store):
    for scheme in store.list():
        if scheme.id in CHECKED:
            assert scheme.checked_on.isoformat() in ("2026-12-17", "2026-12-18")
        else:                     # never claim a check that was not done
            assert scheme.checked_on is None and scheme.last_date is None
            assert "may be old" in scheme.notes[0].en
        assert scheme.details_url.startswith("https://www.myscheme.gov.in/")


def test_scholarships_close_31_december_and_use_nsp_helpdesk(store):
    for sid in ("csss", "pragati"):
        s = store.get(sid)
        assert s.last_date.isoformat() == "2026-12-31"
        assert s.apply_url == "https://scholarships.gov.in/"
        assert s.help_url == "https://scholarships.gov.in/nsphelpdesk"


def test_pension_has_no_date_and_points_to_local_office(store):
    s = store.get("ignoaps")
    assert s.last_date is None
    assert "local office" in s.last_date_note.en
    assert "Gram Panchayat" in s.help_text.en


def test_csss_explains_percentile_is_not_marks(store):
    notes = " ".join(n.en for n in store.get("csss").notes)
    assert "80th percentile is not the same as 80% marks" in notes


def test_api_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "mode": "local"}


def test_api_list_schemes():
    r = client.get("/api/schemes")
    assert r.status_code == 200
    schemes = r.json()["schemes"]
    assert {s["id"] for s in schemes} == EXPECTED_IDS
    for s in schemes:
        assert s["name"]["en"] and s["name"]["hi"]
        assert "rules" not in s  # the list stays small


def test_api_scheme_details():
    r = client.get("/api/schemes/pragati")
    assert r.status_code == 200
    body = r.json()
    assert body["benefit"]["en"] == "Rs 50,000 for each year of study"
    assert len(body["rules"]) == 6


def test_api_unknown_scheme_is_404():
    r = client.get("/api/schemes/not-a-scheme")
    assert r.status_code == 404


def test_bad_app_mode_is_rejected(monkeypatch):
    monkeypatch.setenv("APP_MODE", "cloud")
    with pytest.raises(ValueError):
        get_settings()
