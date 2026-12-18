"""What the app says aloud.

The server writes every sentence itself, from a question or a checked answer,
so nobody can use the API to read out (and charge us for) any text they like.

Question audio is the same for everyone, so it is made once and kept. Audio of
a person's own answer is never kept or logged.

In local mode there is no audio, only the text: the browser's own voice reads it.
"""

from datetime import date

from .parsing import date_readback
from .validation import clean_value

LANGS = ("en", "hi")

AGAIN = {"en": "Sorry, I did not understand. Please say it again, or type it.",
         "hi": "माफ़ कीजिए, समझ में नहीं आया। कृपया दोबारा बोलें, या लिखें।"}
_CHECK = {"en": "Is this right?", "hi": "क्या यह सही है?"}
_OR = {"en": "or", "hi": "या"}


def question_text(question: dict, lang: str) -> str:
    text = question["label"][lang]
    options = [o["label"][lang] for o in question.get("options", [])]
    if question["type"] == "year":
        return text
    if options:
        text += f" {', '.join(options[:-1])}, {_OR[lang]} {options[-1]}?"
    return text


def _amount(n: int, lang: str) -> str:
    """250000 -> '2 lakh 50 thousand rupees', so it cannot be misheard as 2.5 or 25 lakh."""
    names = {"en": ("crore", "lakh", "thousand", "rupees"), "hi": ("करोड़", "लाख", "हज़ार", "रुपये")}[lang]
    parts = []
    for size, name in zip((10_000_000, 100_000, 1_000), names):
        if n >= size:
            parts.append(f"{n // size} {name}")
            n %= size
    if n or not parts:
        parts.append(str(n))
    return " ".join(parts + [names[3]])


def answer_text(question: dict, value, lang: str, today) -> str | None:
    """The sentence that reads an answer back, or None if the answer is not valid."""
    value = clean_value(question["type"], value, today)
    if value is None:
        return None
    kind = question["type"]
    if kind == "amount":
        said = _amount(value, lang)
    elif kind == "date":
        said = date_readback(date.fromisoformat(value))[lang]
    elif kind in ("phone", "pin"):
        said = ", ".join(str(value))            # one digit at a time
    elif question.get("options"):
        said = next((o["label"][lang] for o in question["options"] if str(o["value"]) == str(value)), None)
        if said is None:
            return None
    else:
        said = str(value)
    return f"{said}{'।' if lang == 'hi' else '.'} {_CHECK[lang]}"


class NoSpeaker:
    def say(self, text: str, lang: str, keep: bool) -> bytes | None:
        return None


def make_speaker(settings):
    if settings.app_mode == "local":
        return NoSpeaker()
    from .aws import PollySpeaker

    return PollySpeaker(settings.uploads_bucket, settings.aws_region)
