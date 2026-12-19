"""Voice: what is said aloud, what is kept, and answers the way people say them."""

import base64
import io
from datetime import date

import boto3
import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient
from moto import mock_aws

from app import main, speech
from app.aws import PollySpeaker
from app.parsing import parse_answer
from app.questions import PROFILE_BY_ID, PROFILE_QUESTIONS, SCHEME_QUESTIONS

TODAY = date(2026, 12, 18)
client = TestClient(main.app)


@pytest.mark.parametrize("field,value,lang,expected", [
    ("income", 250000, "hi", "2 लाख 50 हज़ार रुपये। क्या यह सही है?"),
    ("income", 240500, "en", "2 lakh 40 thousand 500 rupees. Is this right?"),
    ("income", 0, "en", "0 rupees. Is this right?"),
    ("dob", "2005-08-15", "hi", "15 अगस्त 2005। क्या यह सही है?"),
    ("pin", "110001", "en", "1, 1, 0, 0, 0, 1. Is this right?"),
    ("bpl", "not_sure", "hi", "पता नहीं। क्या यह सही है?"),
    ("year", 2, "en", "Year 2. Is this right?"),
    ("name", "Sunita Kumari", "en", "Sunita Kumari. Is this right?"),
])
def test_answers_are_read_back(field, value, lang, expected):
    assert speech.answer_text(PROFILE_BY_ID[field], value, lang, TODAY) == expected


def test_every_question_can_be_read_in_both_languages():
    for q in PROFILE_QUESTIONS + [q for qs in SCHEME_QUESTIONS.values() for q in qs]:
        for lang in speech.LANGS:
            assert q["label"][lang] in speech.question_text(q, lang)
    assert speech.question_text(PROFILE_BY_ID["bpl"], "en").endswith("Yes, No, or Not sure?")


def test_local_mode_gives_text_for_the_browser_voice(monkeypatch):
    monkeypatch.setattr(main, "speaker", speech.NoSpeaker())
    r = client.get("/api/speech/questions/income?lang=hi").json()
    assert r == {"text": PROFILE_BY_ID["income"]["label"]["hi"], "audio": None}
    assert client.get("/api/speech/questions/csss.regular_degree?lang=en").status_code == 200
    assert client.get("/api/speech/again?lang=hi").json()["text"] == speech.PHRASES["again"]["hi"]


def test_several_answers_are_read_back_together():
    body = {"lang": "hi", "answers": [{"question_id": "name", "value": "Sunita Kumari"}, {"question_id": "income", "value": 300000}]}
    assert client.post("/api/speech/answers", json=body).json()["text"] == \
        "नाम: Sunita Kumari। परिवार की सालाना आय: 3 लाख रुपये। क्या यह सब सही है?"
    body["answers"][1]["value"] = "anything I like"
    assert client.post("/api/speech/answers", json=body).status_code == 404
    assert client.get("/api/speech/yes_no?lang=en").status_code == 200
    assert client.get("/api/speech/advert?lang=en").status_code == 404


def test_only_our_own_sentences_can_be_spoken():
    assert client.get("/api/speech/questions/nope?lang=en").status_code == 404
    assert client.get("/api/speech/questions/income?lang=fr").status_code == 422
    for bad in ({"question_id": "income", "value": "read this advert"}, {"question_id": "nope", "value": 1}):
        assert client.post("/api/speech/answer", json={**bad, "lang": "en"}).status_code == 404


class FakePolly:
    def __init__(self, error=False):
        self.said, self.error = [], error

    def synthesize_speech(self, **kw):
        if self.error:
            raise ClientError({"Error": {"Code": "ThrottlingException"}}, "SynthesizeSpeech")
        self.said.append(kw)
        return {"AudioStream": io.BytesIO(b"mp3")}


@pytest.fixture
def bucket(monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(k, "testing")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(Bucket="voice-test", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
        yield lambda: [o["Key"] for o in s3.list_objects_v2(Bucket="voice-test").get("Contents", [])]


def test_question_audio_is_made_once_and_answers_are_never_kept(bucket, monkeypatch):
    polly = FakePolly()
    monkeypatch.setattr(main, "speaker", PollySpeaker("voice-test", "ap-south-1", polly))
    for _ in range(3):
        r = client.get("/api/speech/questions/income?lang=hi").json()
        assert base64.b64decode(r["audio"]) == b"mp3"
    assert len(polly.said) == 1 and polly.said[0]["LanguageCode"] == "hi-IN"
    kept = bucket()
    assert len(kept) == 1 and kept[0].startswith("audio/")
    client.post("/api/speech/answer", json={"question_id": "income", "value": 180000, "lang": "en"})
    assert len(polly.said) == 2 and bucket() == kept


def test_if_polly_fails_the_text_still_comes_back(bucket, monkeypatch, caplog):
    monkeypatch.setattr(main, "speaker", PollySpeaker("voice-test", "ap-south-1", FakePolly(error=True)))
    r = client.post("/api/speech/answer", json={"question_id": "name", "value": "Sunita Kumari", "lang": "en"})
    assert r.json() == {"text": "Sunita Kumari. Is this right?", "audio": None}
    assert "Sunita" not in caplog.text


@pytest.mark.parametrize("kind,said,value", [
    ("phone", "nine eight double seven six five four three two one", "9877654321"),
    ("phone", "नौ आठ सात छह पाँच चार तीन दो एक शून्य", "9876543210"),
    ("phone", "98765 43210.", "9876543210"),
    ("phone", "double 98 76543210", None),
    ("phone", "my number is 9876543210", None),
    ("pin", "one one zero zero zero one", "110001"),
    ("pin", "११०००१", "110001"),
    ("yesno3", "हाँ जी", "yes"),
    ("yesno3", "हाँ हाँ", "yes"),
    ("yesno", "हां, हां, हां", "yes"),
    ("yesno", "जी हाँ बिल्कुल", "yes"),
    ("yesno", "haan haan", "yes"),
    ("yesno", "yes yes", "yes"),
    ("yesno", "नहीं नहीं", "no"),
    ("yesno3", "no no no", "no"),
    ("yesno3", "पता नहीं पता नहीं", "not_sure"),
    ("yesno", "पता नहीं पता नहीं", None),     # this question has no "not sure"
    ("yesno3", "हाँ नहीं", None),              # mixed: ask again
    ("yesno3", "नहीं हाँ", None),
    ("yesno3", "नहीं पता नहीं", None),
    ("yesno", "Yes, I am.", "yes"),
    ("yesno", "No, I am not", "no"),
    ("yesno3", "पता नहीं", "not_sure"),
    ("date", "पंद्रह अगस्त दो हज़ार पाँच", "2005-08-15"),
    ("amount", "two lakh forty thousand rupees", 240000),
    ("amount", "ढाई लाख रुपये", 250000),
    ("year", "दूसरे साल में", 2),
])
def test_spoken_answers(kind, said, value):
    r = parse_answer(kind, said, TODAY)
    assert (r.value if r.ok else None) == value


@pytest.mark.parametrize("said", [
    "3rd january 2006", "January 3rd, 2006", "third of January 2006", "3 1 2006", "3rd January 20 06",
    "3rd january twenty zero six", "third january two thousand six", "3 जनवरी 2006 को", "3rd जनवरी 2006",
    "थर्ड जनवरी 2006", "जनवरी की 3 तारीख 2006", "तीन जनवरी दो हज़ार छह", "my date of birth is 3rd January 2006",
    "3rd January 2006 3rd January 2006", "3rd January 3rd January 2006", "03/01/2006",
])
def test_one_date_said_many_ways(said):
    assert parse_answer("date", said, TODAY).value == "2006-01-03"


@pytest.mark.parametrize("said,value", [
    ("twenty third march nineteen ninety eight", "1998-03-23"),
    ("31 december 2000", "2000-12-31"),
    ("3rd january", None), ("january 2006", None), ("3rd january twenty six", None),
    ("3 january 2006 or 4 january 2006", None), ("31 february 2006", None), ("45 january 2006", None),
])
def test_unclear_dates_are_asked_again(said, value):
    assert parse_answer("date", said, TODAY).value == value


def test_questions_for_a_parent_say_their_and_leave_out_college():
    from fastapi.testclient import TestClient

    from app.main import app
    from app.questions import PROFILE_QUESTIONS

    client = TestClient(app)

    def say(**q):
        return client.get("/api/speech/questions/name", params={"lang": "hi", **q}).json()["text"]
    assert say(who="parent") == "उनका पूरा नाम क्या है?" and say() == "आपका पूरा नाम क्या है?"
    assert client.get("/api/speech/questions/name?lang=hi&who=other").status_code == 422
    for q in PROFILE_QUESTIONS:
        student = q["id"] == "is_student" or "show_if" in q
        assert ("label_parent" in q) == (not student)
        assert student or ("your" not in q["label_parent"]["en"].lower() and "आप" not in q["label_parent"]["hi"])
