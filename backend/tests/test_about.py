"""The "tell me about yourself" agent, with a made-up model. Nothing reaches Google or AWS."""

from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from strands.models.gemini import GeminiModel

from app import main
from app.about import AboutAgent, Notes, hide_long_numbers

TODAY = date(2026, 12, 18)
client = TestClient(main.app)


def note(said, field, words, answer=""):
    n = Notes(said, TODAY)
    reply = n.add(field, words, answer)
    return n.found[field]["value"] if reply == "noted" else reply


@pytest.mark.parametrize("said,field,words,answer,value", [
    ("My name is Sunita Kumari.", "name", "Sunita Kumari", "", "Sunita Kumari"),
    ("मेरा नाम सुनीता कुमारी है", "name", "सुनीता कुमारी", "", "Sunita Kumari"),
    ("we earn about 3 lakh a year", "income", "3 lakh", "", 300000),
    ("घर की आय ढाई लाख है", "income", "ढाई लाख", "", 250000),
    ("born on 3rd January 2006,", "dob", "3rd January 2006", "", "2006-01-03"),
    ("I'm in first year engineering", "year", "first year", "", 1),
    ("I'm in first year engineering", "is_student", "first year engineering", "yes", "yes"),
    ("my daughter is in college", "gender", "my daughter", "", "female"),
    ("हमारे पास बीपीएल कार्ड है", "bpl", "बीपीएल कार्ड है", "yes", "yes"),
    ("call 98765 43210", "mobile", "98765 43210", "", "9876543210"),
])
def test_details_are_worked_out_by_fixed_code(said, field, words, answer, value):
    assert note(said, field, words, answer) == value


@pytest.mark.parametrize("said,field,words,answer", [
    ("My name is Sunita", "name", "Sunita Kumari", ""),                 # not said
    ("My father is Ramesh", "guardian_name", "Rakesh", ""),             # a similar name is another person
    ("we earn 25 lakh", "income", "5 lakh", ""),                        # part of a number
    ("we earn 2 lakh 40 thousand", "income", "2 lakh", ""),             # part of an amount
    ("we earn 2 to 3 lakh", "income", "3 lakh", ""),                    # a range
    ("हम 2 से 3 लाख कमाते हैं", "income", "3 लाख", ""),
    ("we earn 2-3 lakh", "income", "3 lakh", ""),
    ("we earn 20 thousand a month", "income", "20 thousand", ""),       # not yearly
    ("हर महीने 20 हज़ार", "income", "20 हज़ार", ""),
    ("My name is Sunita", "gender", "Sunita", ""),                      # never from a name
    ("we are very poor", "bpl", "very poor", "yes"),                    # never from income
    ("I am 20 years old", "dob", "20 years old", ""),                   # an age is not a date
    ("I have a card", "aadhaar", "card", ""),
    ("I study", "is_student", "I study", "approved"),
])
def test_what_the_agent_may_not_add(said, field, words, answer):
    assert str(note(said, field, words, answer)).startswith("refused")


def test_a_pin_inside_the_address_is_its_own_detail():
    n = Notes("gaon Rampur, zila Sitapur, pin 261001", TODAY)
    assert n.add("address", "gaon Rampur, zila Sitapur, pin 261001") == "noted"
    assert {k: v["value"] for k, v in n.found.items()} == {"address": "gaon Rampur, zila Sitapur", "pin": "261001"}


def test_two_different_answers_are_left_for_the_person():
    n = Notes("income 2 lakh, sorry, income 3 lakh", TODAY)
    assert n.add("income", "2 lakh") == "noted"
    assert n.add("income", "3 lakh").startswith("refused") and n.found == {}


class FakeModel:
    """Stands in for Google's client. Each turn is a list of tool calls, text, or an error."""

    def __init__(self, *turns):
        self.turns, self.requests = list(turns), []
        self.aio = SimpleNamespace(models=self)

    async def generate_content_stream(self, **request):
        self.requests.append(request)
        turn = self.turns.pop(0) if self.turns else "done"
        if isinstance(turn, Exception):
            raise turn
        parts = [types.Part(text=turn)] if isinstance(turn, str) else [
            types.Part(function_call=types.FunctionCall(name="note_detail", args=a)) for a in turn]

        async def chunks():
            yield types.GenerateContentResponse(candidates=[types.Candidate(
                content=types.Content(role="model", parts=parts), finish_reason="STOP")])
        return chunks()


@pytest.fixture
def agent(monkeypatch):
    def use(*turns):
        fake = FakeModel(*turns)
        monkeypatch.setattr(main, "about_agent", AboutAgent(lambda: GeminiModel(client=fake, model_id="m"), True))
        return fake
    return use


def ask(text, **profile):
    return client.post("/api/about", json={"text": text, "profile": profile})


def test_agent_notes_details_and_compares_them_with_the_profile(agent):
    fake = agent([{"field": "name", "words": "Sunita Kumari"}, {"field": "income", "words": "3 lakh"}])
    fields = {f["field"]: f for f in ask("I am Sunita Kumari, we earn about 3 lakh", income=250000).json()["fields"]}
    assert fields["name"]["status"] == "new" and fields["name"]["words"] == "Sunita Kumari"
    assert fields["income"]["status"] == "different" and fields["income"]["profile_value"] == 250000
    assert len(fake.requests) == 1          # nothing was refused, so it is not asked again


def test_agent_can_correct_a_refused_detail(agent):
    fake = agent([{"field": "income", "words": "2 lakh"}], [{"field": "income", "words": "2 lakh 40 thousand"}])
    r = ask("we earn 2 lakh 40 thousand").json()
    assert r["fields"][0]["document_value"] == 240000 and len(fake.requests) == 2


def test_agent_stops_after_one_correction(agent):
    fake = agent(*[[{"field": "income", "words": "not said"}]] * 9)
    assert ask("hello").json() == {"fields": []} and len(fake.requests) == 2


def test_a_failure_keeps_what_was_already_checked(agent):
    agent([{"field": "name", "words": "Sunita Kumari"}, {"field": "pin", "words": "none"}], RuntimeError("x"))
    assert len(ask("I am Sunita Kumari").json()["fields"]) == 1


def test_a_failure_with_nothing_found_says_so_and_logs_no_words(agent, caplog):
    agent(RuntimeError("secret Sunita"))
    assert ask("I am Sunita").status_code == 503 and "Sunita" not in caplog.text


def test_long_numbers_never_reach_the_ai(agent):
    fake = agent("done")
    ask("my Aadhaar is 1234 5678 9012 and phone 98765 43210")
    sent = str(fake.requests)
    assert "5678" not in sent and "98765 43210" in sent
    assert "[number removed]" in hide_long_numbers("a/c 123456789012")


def test_without_a_model_the_box_is_hidden(monkeypatch):
    monkeypatch.setattr(main, "about_agent", None)
    assert client.get("/api/questions").json()["about"]["available"] is False
    assert ask("hello").status_code == 503


def test_text_length_is_limited():
    assert ask("x" * 1001).status_code == 422 and ask("").status_code == 422


@pytest.mark.parametrize("field, words", [("category", "SC"), ("disability", "disability")])
def test_category_and_disability_are_never_picked_out_by_the_ai(field, words):
    n = Notes("I am SC and have a disability", TODAY)
    assert n.add(field, words, "yes").startswith("refused") and not n.found
