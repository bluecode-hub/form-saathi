""""Ask about this scheme", with a made-up model. Nothing reaches Google or AWS."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.ask import AskAgent, AskUnavailable, Reply, browse_lines, checked, main_lines
from app.browse import read_file

client = TestClient(main.app)
LINES = ["Name: CSSS", "What you get: Rs 12,000 a year for the first three years", "Last date: 31 December 2026"]


def reply(answer, lines=(2,), kind="answer"):
    return Reply(kind=kind, answer=answer, lines=list(lines))


def test_a_good_answer_shows_the_lines_it_came_from():
    assert checked(reply("You can get Rs 12000 a year."), LINES, "en") == {
        "kind": "answer", "answer": "You can get Rs 12000 a year.", "lines": [LINES[1]]}


@pytest.mark.parametrize("bad", [
    reply("Rs 20,000 a year."),                     # a number that is not in the line
    reply("The last date is 31 December 2026."),    # right, but from another line than it says
    reply("Rs 12,000 a year.", []),                 # no line
    reply("Rs 12,000 a year.", [2, 9]),             # a line that does not exist
    reply("हर साल 12,000 रुपये।"),                     # wrong language
    reply(""), reply("word " * 200), reply("", [], "not_here"), None,
])
def test_an_answer_that_cannot_be_checked_is_not_shown(bad):
    assert checked(bad, LINES, "en") == {"kind": "not_here"}


@pytest.mark.parametrize("text, lang", [
    ("Yes, you are eligible.", "en"), ("You are not eligible for this.", "en"), ("You will get Rs 12,000 a year.", "en"),
    ("You can apply.", "en"), ("हाँ, आप पात्र हैं।", "hi"), ("आप आवेदन कर सकते हैं।", "hi"),
])
def test_the_ai_never_says_who_is_eligible(text, lang):
    assert checked(reply(text), LINES, lang) == {"kind": "about_me"}


def test_hindi_digits_and_commas_are_the_same_number():
    assert checked(reply("हर साल १२,००० रुपये।"), LINES, "hi")["kind"] == "answer"


def test_every_scheme_has_lines_in_both_languages():
    for s in main.store.list():
        for lang in ("en", "hi"):
            lines = main_lines(s, lang)
            assert len(lines) >= 8 and all(lines)
    assert "Last date: 31 December 2026" in main_lines(main.store.get("csss"), "en")
    for s in read_file():
        assert len(browse_lines(s, "hi")) >= 4


@pytest.fixture
def agent(monkeypatch):
    seen = {}

    def use(result):
        def answer(question, lines, lang):
            seen.update(question=question, lines=lines, lang=lang)
            if isinstance(result, Exception):
                raise result
            return checked(result, lines, lang)
        monkeypatch.setattr(main, "ask_agent", SimpleNamespace(answer=answer))
        return seen
    return use


def ask(question="Which documents?", scheme="csss", lang="en", **extra):
    return client.post("/api/ask", json={"scheme_id": scheme, "question": question, "lang": lang, **extra})


def test_api_answers_from_that_scheme_only(agent):
    seen = agent(reply("You get Rs 12,000 a year.", [3]))
    r = ask().json()
    assert r["kind"] == "answer" and "12,000" in r["lines"][0] and "speech" not in r
    assert not any("Pragati Scholarship for Girls" in line for line in seen["lines"])


def test_api_works_for_schemes_to_read(agent):
    one = read_file()[0]
    agent(reply("x", [], "not_here"))
    assert ask(scheme=one.id).json() == {"kind": "not_here"}


def test_a_spoken_question_gets_a_spoken_answer(agent):
    agent(reply("", [], "not_here"))
    assert "official page" in ask(aloud=True).json()["speech"]["text"]


def test_api_problems(agent, monkeypatch):
    agent(AskUnavailable())
    assert ask().status_code == 503
    assert ask(scheme="nope").status_code == 404
    assert ask("x" * 301).status_code == 422 and ask("").status_code == 422
    monkeypatch.setattr(main, "ask_agent", None)
    assert ask().status_code == 503 and client.get("/api/questions").json()["ask"]["available"] is False


def test_long_numbers_never_reach_the_ai(monkeypatch):
    sent = []

    def fake_agent(**settings):
        assert settings["tools"] == []          # it can only answer, not act
        return lambda prompt, **_: sent.append(prompt) or SimpleNamespace(structured_output=reply("", [], "not_here"))
    monkeypatch.setattr("strands.Agent", fake_agent)
    AskAgent(lambda: None).answer("my Aadhaar is 1234 5678 9012", LINES, "en")
    assert "5678" not in sent[0] and "my Aadhaar is" in sent[0]


def test_a_failure_logs_no_words(caplog):
    def broken():
        raise RuntimeError("secret question")
    with pytest.raises(AskUnavailable):
        AskAgent(broken).answer("secret", LINES, "en")
    assert "ask agent failed" in caplog.text and "secret" not in caplog.text
