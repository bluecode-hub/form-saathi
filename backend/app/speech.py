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

# Fixed sentences, by name.
PHRASES = {
    "again": {"en": "Sorry, I did not understand. Please say it again, or type it.",
              "hi": "माफ़ कीजिए, समझ में नहीं आया। कृपया दोबारा बोलें, या लिखें।"},
    "yes_no": {"en": "Please say yes or no.", "hi": "कृपया हाँ या नहीं बोलें।"},
    "retry": {"en": "All right. Please say it again.", "hi": "ठीक है। कृपया फिर से बोलें।"},
    "search": {"en": "Which scheme are you looking for? You can say the name of your state too.",
               "hi": "आप कौन-सी योजना खोज रहे हैं? आप अपने राज्य का नाम भी बोल सकते हैं।"},
    "ask": {"en": "What do you want to know about this scheme?", "hi": "आप इस योजना के बारे में क्या जानना चाहते हैं?"},
    "ask_not_here": {"en": "I do not have this. Please check the official page.",
                     "hi": "यह जानकारी मेरे पास नहीं है। कृपया आधिकारिक पेज देखें।"},
    "ask_about_me": {"en": "I cannot decide this. Please check the rules of this scheme.",
                     "hi": "यह मैं तय नहीं कर सकता। कृपया इस योजना के नियम देखें।"},
    "about": {"en": "Tell me about yourself. For example: your name, your date of birth, "
                    "what you study, and your family's income in a year.",
              "hi": "अपने बारे में बताइए। जैसे: आपका नाम, जन्म तिथि, आप क्या पढ़ते हैं, "
                    "और आपके परिवार की सालाना आय।"},
}
_ALL_CHECK = {"en": "Is all of this right?", "hi": "क्या यह सब सही है?"}
_CHECK = {"en": "Is this right?", "hi": "क्या यह सही है?"}
_OR = {"en": "or", "hi": "या"}


def question_text(question: dict, lang: str, who: str = "me") -> str:
    label = question.get("label_parent") if who == "parent" else None
    text = (label or question["label"])[lang]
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


def _spoken_value(question: dict, value, lang: str, today) -> str | None:
    """How an answer is said, or None if it is not valid."""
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
    return said


def _end(lang: str) -> str:
    return "।" if lang == "hi" else "."


def answer_text(question: dict, value, lang: str, today) -> str | None:
    """Reads one answer back."""
    said = _spoken_value(question, value, lang, today)
    return said and f"{said}{_end(lang)} {_CHECK[lang]}"


def answers_text(answers: list[tuple[dict, object]], lang: str, today) -> str | None:
    """Reads several answers back, each with its name: 'Name: Sunita Kumari. ...'"""
    parts = []
    for question, value in answers:
        said = _spoken_value(question, value, lang, today)
        if said is None:
            return None
        parts.append(f"{question['short'][lang]}: {said}{_end(lang)}")
    return " ".join(parts + [_ALL_CHECK[lang]]) if parts else None


class NoSpeaker:
    def say(self, text: str, lang: str, keep: bool) -> bytes | None:
        return None


def make_speaker(settings):
    if settings.app_mode == "local":
        return NoSpeaker()
    from .aws import PollySpeaker

    return PollySpeaker(settings.uploads_bucket, settings.aws_region)
