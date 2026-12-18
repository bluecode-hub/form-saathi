"""The Gemini backup, with made-up replies. Nothing reaches Google."""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from strands.models.gemini import GeminiModel

from app import agent, main
from app.config import get_settings
from app.documents import AgentPhotoReader, ReaderUnavailable, UnreadablePhoto, make_photo_reader

PHOTO = (Path(__file__).resolve().parent.parent / "samples" / "sample-income-certificate.png").read_bytes()
TODAY = date(2026, 12, 18)
INCOME = {"readable": True, "kind": "income_certificate", "name": "Smt. Sunita Kumari", "income": "Rs 1,80,000/-"}


class FakeGemini:
    """Stands in for Google's client: answers by filling in the agent's form."""

    def __init__(self, reply):
        self.reply, self.requests = reply, []
        self.aio = SimpleNamespace(models=self)

    async def generate_content_stream(self, **request):
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply

        async def chunks():
            call = types.FunctionCall(name="DocumentText", args=self.reply)
            yield types.GenerateContentResponse(candidates=[types.Candidate(
                content=types.Content(role="model", parts=[types.Part(function_call=call)]), finish_reason="STOP")])
        return chunks()


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setenv("PHOTO_MODEL", "gemini")
    monkeypatch.setenv("GEMINI_MODEL_ID", "test-model")
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    monkeypatch.delenv("GEMINI_KEY_PARAMETER", raising=False)

    def use(reply):
        fake = FakeGemini(reply)
        monkeypatch.setattr(agent, "gemini_model", lambda model_id, api_key: GeminiModel(client=fake, model_id=model_id))
        return make_photo_reader(get_settings()), fake
    return use


def test_gemini_goes_through_the_same_agent_and_checks(gemini):
    reader, fake = gemini(INCOME)
    assert reader.read(PHOTO, TODAY)["fields"] == {"name": "Sunita Kumari", "income": 180000}
    sent = fake.requests[0]
    assert sent["model"] == "test-model"
    assert any(p.get("inline_data") for c in sent["contents"] for p in c["parts"])


def test_gemini_never_guesses_an_unreadable_photo(gemini):
    reader, _ = gemini({"readable": False, "kind": "other"})
    with pytest.raises(UnreadablePhoto):
        reader.read(PHOTO, TODAY)


def test_gemini_failure_is_one_try_and_logs_no_details(gemini, caplog):
    reader, fake = gemini(RuntimeError("secret Sunita"))
    with pytest.raises(ReaderUnavailable):
        reader.read(PHOTO, TODAY)
    assert len(fake.requests) == 1 and "Sunita" not in caplog.text


def test_missing_key_does_not_stop_the_app(gemini, monkeypatch):
    reader, _ = gemini(INCOME)
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(ReaderUnavailable):
        reader.read(PHOTO, TODAY)


def test_key_on_aws_comes_from_parameter_store(monkeypatch):
    import boto3
    from moto import mock_aws
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(k, "testing")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    with mock_aws():
        boto3.client("ssm", region_name="ap-south-1").put_parameter(Name="/k", Value="fake", Type="SecureString")
        assert agent.gemini_key("/k", "ap-south-1") == "fake"


def test_the_screen_is_told_to_allow_samples_only(gemini, monkeypatch):
    reader, _ = gemini(INCOME)
    monkeypatch.setattr(main, "photo_reader", reader)
    r = TestClient(main.app).get("/api/documents/samples").json()
    assert r["reads_photos"] and r["samples_only"]


def test_bedrock_stays_the_default(monkeypatch):
    for k in ("PHOTO_MODEL", "GEMINI_MODEL_ID"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("BEDROCK_MODEL_ID", "some-model")
    reader = make_photo_reader(get_settings())
    assert isinstance(reader, AgentPhotoReader) and not reader.samples_only


def test_gemini_needs_a_model_name(monkeypatch):
    monkeypatch.setenv("PHOTO_MODEL", "gemini")
    monkeypatch.delenv("GEMINI_MODEL_ID", raising=False)
    with pytest.raises(ValueError, match="GEMINI_MODEL_ID"):
        get_settings()
