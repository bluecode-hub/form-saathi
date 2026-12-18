"""Reading document photos. The real Strands agent runs here with a made-up model,
so these tests need no AWS account and no internet."""

import json
import logging
from datetime import date
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from strands.models import Model

from app import main
from app.agent import DocumentText, StrandsDocumentReader, values_from_text
from app.documents import AgentPhotoReader
from app.uploads import MAX_SIDE, MAX_UPLOAD_BYTES, MemoryUploadStore, open_photo, to_jpeg

client = TestClient(main.app)
TODAY = date(2026, 12, 18)
SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def photo(name):
    return (SAMPLES / f"{name}.png").read_bytes()


def check(data, profile=None):
    link = client.post("/api/uploads").json()
    up = client.post(link["url"], content=data)
    assert up.status_code == 200, up.text
    return client.post("/api/documents/check", json={"upload_id": link["upload_id"], "profile": profile or {}})


def fields(response):
    assert response.status_code == 200, response.text
    return {f["field"]: f for f in response.json()["fields"]}


class MadeUpModel(Model):
    """Answers like a real model would, with a fixed document."""

    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.seen = answer, error, []

    def get_config(self):
        return {}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.seen.append({"messages": messages, "tools": [t["name"] for t in tool_specs or []]})
        if self.error:
            raise self.error
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": "t1", "name": tool_specs[0]["name"]}}}}
        yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(self.answer)}}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "tool_use"}}


@pytest.fixture
def use_model(monkeypatch):
    def install(answer=None, error=None):
        model = MadeUpModel(answer, error)
        monkeypatch.setattr(main, "photo_reader", AgentPhotoReader(StrandsDocumentReader(model)))
        return model
    return install


INCOME = {"readable": True, "kind": "income_certificate", "name": "Sunita Kumari",
          "guardian_name": "Shri Ramesh Kumar", "income": "Rs 1,80,000/- (Rupees one lakh eighty thousand only)"}


# ---------------------------------------------------------------- the agent

def test_agent_reads_a_certificate_and_finds_the_mismatch(use_model):
    model = use_model(INCOME)
    got = fields(check(photo("sample-income-certificate"), {"income": 250000, "guardian_name": "Ramesh Kumar"}))
    assert got["income"]["status"] == "different"
    assert (got["income"]["profile_value"], got["income"]["document_value"]) == (250000, 180000)
    assert got["guardian_name"]["status"] == "same"      # "Shri" is not part of the name
    assert got["name"]["status"] == "new"
    # It was sent the photo, and its only tool is the form it fills in.
    assert "image" in model.seen[0]["messages"][0]["content"][0]
    assert model.seen[0]["tools"] == ["DocumentText"]


def test_unreadable_photo_gives_no_values(use_model):
    use_model({"readable": False, "kind": "other", "name": "Sunita Kumari"})
    r = check(photo("sample-marksheet"))
    assert r.status_code == 422 and r.json()["detail"] == "unreadable"


def test_very_blurry_photo_is_refused_before_the_ai_is_asked(use_model):
    model = use_model(INCOME)
    assert check(photo("sample-blurry")).status_code == 422
    assert model.seen == []


def test_readable_photo_with_nothing_usable_is_unreadable(use_model):
    use_model({"readable": True, "kind": "marksheet", "dob": "15/08"})
    assert check(photo("sample-marksheet")).status_code == 422


def test_model_failure_is_reported_without_leaking_anything(use_model, caplog):
    use_model(error=RuntimeError("secret Sunita Kumari"))
    with caplog.at_level(logging.DEBUG, logger="form_saathi"):
        r = check(photo("sample-marksheet"))
    assert r.status_code == 503
    assert "Sunita" not in r.text
    assert "Sunita" not in " ".join(x.getMessage() for x in caplog.records if x.name.startswith("form_saathi"))


def test_reading_prints_nothing(use_model, capsys):
    use_model(INCOME)
    check(photo("sample-income-certificate"))
    out = capsys.readouterr()
    assert "Sunita" not in out.out + out.err


# ---------------------------------------------------------------- checks on each value

def values(**kw):
    return values_from_text(DocumentText(**{"readable": True, "kind": "income_certificate", **kw}), TODAY)


def test_unclear_details_are_dropped():
    assert values(name="Sunita Kumari", income="Rs 1,80,000", unclear=["income"]) == {"name": "Sunita Kumari"}


def test_each_document_gives_only_its_own_details():
    assert values(kind="marksheet", name="Sunita Kumari", income="Rs 1", bpl="yes") == {"name": "Sunita Kumari"}
    assert values(kind="other", name="Sunita Kumari") == {}


@pytest.mark.parametrize("bad", [
    {"income": "about two lakh maybe"}, {"income": "Rs 1,8?,000"}, {"pin": "2260"},
    {"address": "Aadhaar 1234 5678 9012"}, {"address": "A/c 123456789012"},
])
def test_bad_values_are_dropped(bad):
    assert values(**bad) == {}


def test_bpl_is_only_ever_yes():
    assert values(kind="bpl_card", bpl="yes") == {"bpl": "yes"}
    assert values(kind="bpl_card", bpl="no") == {}


def test_similar_names_stay_different():
    assert values(guardian_name="RAKESH KUMAR") == {"guardian_name": "Rakesh Kumar"}
    assert values(name="Kumari Sunita") == {"name": "Kumari Sunita"}
    assert values(name="Srishti Rao") == {"name": "Srishti Rao"}    # "Sri" inside a name stays


# ---------------------------------------------------------------- with no AI

@pytest.fixture
def no_ai(monkeypatch):
    from app.documents import SamplePhotoReader
    monkeypatch.setattr(main, "photo_reader", SamplePhotoReader())


def test_sample_photos_work_without_ai(no_ai):
    assert fields(check(photo("sample-income-certificate")))["income"]["document_value"] == 180000
    assert fields(check(photo("sample-marksheet")))["guardian_name"]["document_value"] == "Rakesh Kumar"
    assert fields(check(photo("sample-bpl-card")))["bpl"]["document_value"] == "yes"
    assert check(photo("sample-blurry")).status_code == 422


def test_made_up_details_are_never_shown_for_another_photo(no_ai):
    img = open_photo(photo("sample-income-certificate"))
    assert check(to_jpeg(img)).status_code == 422


# ---------------------------------------------------------------- uploads

def test_photo_is_deleted_once_read(no_ai):
    link = client.post("/api/uploads").json()
    client.post(link["url"], content=photo("sample-marksheet"))
    up = link["upload_id"]
    assert client.post("/api/documents/check", json={"upload_id": up}).status_code == 200
    assert client.post("/api/documents/check", json={"upload_id": up}).status_code == 404


def test_unread_photos_expire():
    now = [1000.0]
    store = MemoryUploadStore(clock=lambda: now[0])
    uid = store.link()["upload_id"]
    store.put(uid, b"x")
    now[0] += 301
    assert store.take(uid) is None


def test_upload_limits(no_ai):
    url = client.post("/api/uploads").json()["url"]
    assert client.post(url, content=b"x" * (MAX_UPLOAD_BYTES + 1)).status_code == 413
    assert client.post(url, content=b"").status_code == 400
    assert client.post("/api/uploads/not-an-id", content=b"x").status_code == 404
    assert check(b"not a photo").status_code == 422


def test_photos_are_shrunk_and_lose_hidden_details():
    exif = Image.Exif()
    exif[0x010E] = "hidden location"
    buf = BytesIO()
    Image.new("RGB", (4000, 3000), "white").save(buf, format="JPEG", exif=exif)
    small = to_jpeg(open_photo(buf.getvalue()))
    assert max(Image.open(BytesIO(small)).size) == MAX_SIDE
    assert b"hidden location" not in small
