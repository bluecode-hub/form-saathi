"""Understand typed (and later spoken) answers in Hindi and English.

Every parser returns None when it is not sure. The app then asks again.
Nothing here guesses, and names are never changed into other names.
"""

import re
from dataclasses import dataclass
from datetime import date

from .questions import OLDEST_PASS_YEAR, SESSION_YEAR
from .transliterate import devanagari_to_latin, text_to_latin

# ---------------------------------------------------------------- text basics

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def normalize(text: str) -> str:
    """Lower case, Western digits, one spelling for nasal and dotted letters."""
    text = text.translate(_DEVANAGARI_DIGITS)
    text = text.replace("़", "")                     # nukta: ज़ -> ज
    text = text.replace("ँ", "ं")               # ँ -> ं
    text = text.replace("।", " ").replace("॥", " ")  # danda ।
    return " ".join(text.lower().split())


def tokenize(text: str) -> list[str]:
    s = re.sub(r"(?<=\d),(?=\d)", "", text)                # 2,50,000 -> 250000
    s = s.replace("₹", " ")
    s = re.sub(r"(\d)([^\d\s.,])", r"\1 \2", s)            # 2.5lakh -> 2.5 lakh
    s = re.sub(r"([^\d\s.,])(\d)", r"\1 \2", s)
    return re.findall(r"\d+(?:\.\d+)?|[^\s\d.,!?;:()\[\]/\-\"]+", s)


# ---------------------------------------------------------------- numbers

_HINDI_1_TO_99 = """
एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस
इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस
इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ
इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी
इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानबे बानबे तिरानबे चौरानबे पचानबे छियानबे सत्तानबे अट्ठानबे निन्यानबे
""".split()
assert len(_HINDI_1_TO_99) == 99

_ENGLISH = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_ENGLISH_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()

_HINGLISH = {
    "ek": 1, "do": 2, "teen": 3, "tin": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5,
    "chhe": 6, "chhah": 6, "che": 6, "chah": 6, "saat": 7, "sat": 7, "aath": 8, "aat": 8,
    "nau": 9, "das": 10, "gyarah": 11, "gyara": 11, "barah": 12, "bara": 12, "terah": 13,
    "chaudah": 14, "pandrah": 15, "pandra": 15, "solah": 16, "satrah": 17, "atharah": 18,
    "unnis": 19, "unees": 19, "bees": 20, "bis": 20, "pachees": 25, "pachis": 25,
    "pachchis": 25, "tees": 30, "tis": 30, "chalis": 40, "chaalis": 40, "pachas": 50,
    "pachaas": 50, "saath": 60, "sath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
}

NUMBER_WORDS: dict[str, float] = {}
NUMBER_WORDS.update({normalize(w): i + 1 for i, w in enumerate(_HINDI_1_TO_99)})
NUMBER_WORDS.update({normalize(w): v for w, v in
                     {"पाँच": 5, "छः": 6, "छे": 6, "पन्द्रह": 15, "शून्य": 0}.items()})
NUMBER_WORDS.update({w: i for i, w in enumerate(_ENGLISH)})
NUMBER_WORDS.update({w: 20 + 10 * i for i, w in enumerate(_ENGLISH_TENS)})
NUMBER_WORDS.update({"oh": 0})
NUMBER_WORDS.update(_HINGLISH)

# "डेढ़" = 1.5, "ढाई" = 2.5
HALVES = {normalize(w): v for w, v in
          {"डेढ़": 1.5, "dedh": 1.5, "derh": 1.5, "ढाई": 2.5, "dhai": 2.5, "dhaai": 2.5}.items()}
# "सवा दो" = 2.25, "साढ़े तीन" = 3.5, "पौने दो" = 1.75
MODIFIERS = {normalize(w): v for w, v in {
    "सवा": 0.25, "sawa": 0.25, "sava": 0.25,
    "साढ़े": 0.5, "saade": 0.5, "sade": 0.5, "saadhe": 0.5, "sadhe": 0.5,
    "पौने": -0.25, "paune": -0.25, "pone": -0.25,
}.items()}
HUNDRED = {"sau", normalize("सौ"), "hundred"}
BIG = {normalize(w): v for w, v in {
    "thousand": 1e3, "hazar": 1e3, "hazaar": 1e3, "hajar": 1e3, "hajaar": 1e3, "हज़ार": 1e3, "k": 1e3,
    "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "laakh": 1e5, "लाख": 1e5,
    "crore": 1e7, "crores": 1e7, "karod": 1e7, "करोड़": 1e7,
}.items()}

_NUMERIC = re.compile(r"\d+(?:\.\d+)?")


def is_number_token(tok: str) -> bool:
    return bool(_NUMERIC.fullmatch(tok)) or tok in NUMBER_WORDS or tok in HALVES \
        or tok in MODIFIERS or tok in HUNDRED or tok in BIG


def _can_join(current: float, value: float) -> bool:
    """'forty five' and 'do sau pachas' join; 'ek do' does not."""
    if current != int(current) or value != int(value):
        return False
    if current % 100 == 0 and value < 100:
        return True
    return current < 100 and current % 10 == 0 and value < 10


def number_from_tokens(tokens: list[str]) -> float | None:
    total, current = 0.0, 0.0
    seen = False
    modifier = None
    last_big = None
    for tok in tokens:
        if _NUMERIC.fullmatch(tok) or tok in NUMBER_WORDS or tok in HALVES:
            if tok in HALVES and modifier is not None:
                return None
            value = float(tok) if _NUMERIC.fullmatch(tok) else NUMBER_WORDS.get(tok, HALVES.get(tok))
            if modifier is not None:
                value, modifier = value + modifier, None
            if current:
                if not _can_join(current, value):
                    return None
                current += value
            else:
                current = value
            seen = True
        elif tok in MODIFIERS:
            if modifier is not None or current:
                return None
            modifier = MODIFIERS[tok]
        elif tok in HUNDRED:
            if not current:
                if modifier is None:
                    return None
                current, modifier = 1 + modifier, None
            if current >= 100:
                return None
            current *= 100
            seen = True
        elif tok in BIG:
            mult = BIG[tok]
            if last_big is not None and mult >= last_big:
                return None
            if not current:
                if modifier is None:
                    return None
                current, modifier = 1 + modifier, None
            total += current * mult
            current, last_big, seen = 0.0, mult, True
        else:
            return None
    if modifier is not None or not seen:
        return None
    return total + current


_AMOUNT_FILLERS = {normalize(w) for w in """
rs inr rupees rupee rupaye rupay rupe रुपये रुपए रूपये रुपया रूपए रु
and aur और per year years annual annually yearly income family total
saal sal saalana salana साल सालाना प्रति वर्ष है hai only मात्र my is the of
""".split()}


def parse_amount(text: str) -> int | None:
    """'ढाई लाख' -> 250000, 'do lakh 40 hazar' -> 240000, '2.5 lakh' -> 250000."""
    if re.search(r"-\s*[\d०-९]", text):
        return None   # a negative amount is a mistake: ask again
    tokens = [t for t in tokenize(normalize(text)) if t not in _AMOUNT_FILLERS]
    if not tokens:
        return None
    n = number_from_tokens(tokens)
    if n is None or n < 0 or n > 1e9 or abs(n - round(n)) > 1e-6:
        return None
    return int(round(n))


def format_inr(n: int) -> str:
    """250000 -> '2,50,000' (Indian grouping)."""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])


def _short(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def amount_readback(n: int) -> dict:
    if n >= 1e7:
        words = {"en": f"{_short(n / 1e7)} crore", "hi": f"{_short(n / 1e7)} करोड़"}
    elif n >= 1e5:
        words = {"en": f"{_short(n / 1e5)} lakh", "hi": f"{_short(n / 1e5)} लाख"}
    elif n >= 1e3:
        words = {"en": f"{_short(n / 1e3)} thousand", "hi": f"{_short(n / 1e3)} हज़ार"}
    else:
        words = None
    inr = format_inr(n)
    en, hi = f"Rs {inr}", f"{inr} रुपये"
    if words:
        en, hi = f"{en} ({words['en']})", f"{hi} ({words['hi']})"
    return {"en": en, "hi": hi}


# ---------------------------------------------------------------- dates

MONTH_NAMES = {
    "en": ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई",
           "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
}
MONTHS: dict[str, int] = {}
for _i, _m in enumerate(MONTH_NAMES["en"], 1):
    MONTHS[_m.lower()] = _i
    MONTHS[_m.lower()[:3]] = _i
MONTHS["sept"] = 9
for _i, _m in enumerate(MONTH_NAMES["hi"], 1):
    MONTHS[normalize(_m)] = _i
for _w, _i in {"जैनुअरी": 1, "जनुअरी": 1, "फेब्रुअरी": 2, "अप्रेल": 4, "सितम्बर": 9, "अक्तूबर": 10, "नवम्बर": 11, "दिसम्बर": 12}.items():
    MONTHS[normalize(_w)] = _i

# "third" -> 3, and English said while the phone listens in Hindi: "थर्ड" -> 3
_ORDINALS = {normalize(w): str(n) for n, words in {
    1: "first फर्स्ट", 2: "second सेकंड सेकेंड", 3: "third थर्ड", 4: "fourth फोर्थ", 5: "fifth फिफ्थ",
    6: "sixth सिक्स्थ", 7: "seventh सेवंथ", 8: "eighth एट्थ", 9: "ninth नाइंथ", 10: "tenth टेंथ",
    11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth", 15: "fifteenth", 16: "sixteenth",
    17: "seventeenth", 18: "eighteenth", 19: "nineteenth", 20: "twentieth", 30: "thirtieth",
}.items() for w in words.split()}
_DATE_FILLERS = {normalize(w) for w in
                 "st nd rd th of the and year date on तारीख tarikh tareekh सन san साल saal को ko की ki में mein".split()}


def _make_date(d, m, y, today: date) -> date | None:
    try:
        d, m, y = int(d), int(m), int(y)
        if y < 1900:
            return None
        result = date(y, m, d)
    except (TypeError, ValueError):
        return None
    return result if result <= today else None


def _whole(x: float | None) -> int | None:
    return int(x) if x is not None and x == int(x) else None


def parse_date(text: str, today: date) -> date | None:
    """'15/08/2005' (day first), '15 अगस्त 2005', '15 August 2005'."""
    s = normalize(text)
    m = re.fullmatch(r"(\d{1,2})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{4})", s)
    if m:
        return _make_date(m[1], m[2], m[3], today)
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)  # 2005-08-15
    if m:
        return _make_date(m[3], m[2], m[1], today)

    tokens = [_ORDINALS.get(t, t) for t in tokenize(s) if t not in _DATE_FILLERS]
    if len(tokens) == 3 and all(t.isdigit() for t in tokens) and len(tokens[2]) == 4:
        return _make_date(*tokens, today)        # "3 1 2006", day first like 3/1/2006
    # A phone may write the same words twice. Both must give the same date.
    found = {_date_around(tokens, k, today) for k, t in enumerate(tokens) if t in MONTHS} - {None}
    return found.pop() if len(found) == 1 else None


def _date_around(tokens: list[str], k: int, today: date) -> date | None:
    """The date whose month is tokens[k], or None."""
    before, after = [], []
    for t in reversed(tokens[:k]):
        if not is_number_token(t):
            break
        before.insert(0, t)
    for t in tokens[k + 1:]:
        if not is_number_token(t):
            break
        after.append(t)
    if not before and len(after) >= 2:
        before, after = after[:1], after[1:]     # "January 3 2006"
    if not before or not after:
        return None
    day = _whole(number_from_tokens(before))
    if day is None or day > 31:
        day = _whole(number_from_tokens(before[-1:]))
    return _make_date(day, MONTHS[tokens[k]], _year(after), today)


def _year(tokens: list[str]) -> int | None:
    """2006, 'two thousand six', '20 06' or 'nineteen ninety eight'."""
    if re.fullmatch(r"(19|20)\d\d", tokens[0]) and tokens[0] != "2000":
        return int(tokens[0])
    century = _whole(number_from_tokens(tokens[:1]))
    if century in (19, 20) and len(tokens) > 1:
        rest = tokens[1:]
        if NUMBER_WORDS.get(rest[0]) == 0 or rest[0] == "0":
            rest = rest[1:]                      # "twenty zero six"
        n = _whole(number_from_tokens(rest)) if rest else None
        # "twenty six" is not a year, but "20 06" and "nineteen ninety eight" are.
        if n is not None and n < 100 and (n >= 10 or len(rest) < len(tokens) - 1 or rest[0].startswith("0")):
            return century * 100 + n
    return _whole(number_from_tokens(tokens))


def date_readback(d: date) -> dict:
    return {lang: f"{d.day} {MONTH_NAMES[lang][d.month - 1]} {d.year}" for lang in ("en", "hi")}


# ---------------------------------------------------------------- names

_NAME_PREFIXES = [re.compile(p, re.IGNORECASE) for p in (
    r"^(?:my\s+)?(?:father'?s?|guardian'?s?)\s+name\s+is\s+",
    r"^my\s+name\s+is\s+",
    r"^name\s*(?:is\s+|:\s*)",
    r"^(?:i\s+am|i'm|this\s+is)\s+",
    r"^(?:mera|meraa)\s+(?:naam|nam|name)\s+(?:hai\s+)?",
    r"^(?:mere|meri)\s+(?:papa|pita|pitaji|father|abba|guardian)\s+(?:ka|ki)\s+(?:naam|nam|name)\s+(?:hai\s+)?",
    r"^(?:papa|pita|pitaji)\s+ka\s+(?:naam|nam)\s+(?:hai\s+)?",
    r"^(?:main|mai)\s+",
    r"^मेरा\s+नाम\s+(?:है\s+)?",
    r"^(?:मेरे\s+)?(?:पिता|पिताजी|पापा|अभिभावक)\s+का\s+नाम\s+(?:है\s+)?",
    r"^नाम\s+",
    r"^मैं\s+",
)]
_NAME_SUFFIX = re.compile(r"\s+(?:है|hai|hoon|hun|हूं|हूँ)$", re.IGNORECASE)
_LATIN_NAME = re.compile(r"[A-Za-z][A-Za-z.' \-]*")
_HINDI_NAME = re.compile(r"[ऀ-ॣ॰-ॿ][ऀ-ॣ॰-ॿ. \-]*")
_STRIP = " .,!?;:।\"'"


@dataclass
class NameResult:
    value: str            # English letters, as it should appear on forms
    original: str | None  # the Hindi spelling, if it was typed in Hindi


def _title(word: str) -> str:
    return "-".join(p[:1].upper() + p[1:].lower() for p in word.split("-"))


def parse_name(text: str) -> NameResult | None:
    """'मेरा नाम सुनीता कुमारी है' -> Sunita Kumari (to be confirmed)."""
    # The trailing space lets "मेरा नाम" with no name after it match, leaving nothing.
    s = " ".join(text.split()).strip(_STRIP) + " "
    for p in _NAME_PREFIXES:
        s = p.sub("", s, count=1)
    s = _NAME_SUFFIX.sub("", s.strip()).strip(_STRIP)
    if not s or len(s) > 60 or len(s.split()) > 5 or re.search(r"\d", s):
        return None
    if _LATIN_NAME.fullmatch(s):
        if s.islower() or s.isupper():
            s = " ".join(_title(w) for w in s.split())
        return NameResult(value=s, original=None)
    if _HINDI_NAME.fullmatch(s):
        latin = devanagari_to_latin(s)
        if latin is None:
            return None
        return NameResult(value=latin, original=s)
    return None


# ---------------------------------------------------------------- yes / no / not sure

def _phrase(text: str) -> str:
    s = normalize(text)
    s = re.sub(r"[.,!?;:\"]", " ", s)
    s = re.sub(r"\s+(?:है|hai)$", "", " ".join(s.split()))
    return s.strip()


_YES = {_phrase(w) for w in [
    "yes", "y", "yeah", "yep", "haan", "han", "ha", "haa", "ji haan", "ji han", "ji",
    "हाँ", "हां", "हा", "जी हाँ", "जी हां", "जी", "bilkul", "बिल्कुल",
    "हाँ जी", "हाँ हूँ", "haan hoon", "haan ji", "han ji", "yes i am", "yes i do", "yes it is", "yes we are",
]}
_NO = {_phrase(w) for w in [
    "no", "n", "nope", "nahi", "nahin", "nahi hai", "नहीं", "नही", "ना", "na",
    "जी नहीं", "ji nahi", "ji nahin", "नहीं जी", "nahi ji",
    "no i am not", "no i don't", "no i do not", "no it is not", "no we are not",
]}
# "पता नहीं" means "not sure". It is never a "no".
_NOT_SURE = {_phrase(w) for w in [
    "not sure", "not_sure", "dont know", "don't know", "i don't know", "i dont know",
    "do not know", "pata nahi", "pata nahin", "पता नहीं", "पता नही", "नहीं पता",
    "nahi pata", "maloom nahi", "malum nahi", "मालूम नहीं", "shayad", "शायद",
    "maybe", "pakka nahi", "पक्का नहीं",
]}


_MEANING = {**{w: "yes" for w in _YES}, **{w: "no" for w in _NO}, **{w: "not_sure" for w in _NOT_SURE}}


def _all_mean(words: tuple[str, ...], meaning: str) -> bool:
    """True if the words split completely into phrases that all have this meaning."""
    return not words or any(
        _MEANING.get(" ".join(words[:n])) == meaning and _all_mean(words[n:], meaning)
        for n in range(1, min(len(words), 4) + 1)
    )


def parse_yes_no(text: str, allow_not_sure: bool = True) -> str | None:
    s = _phrase(text)
    meaning = _MEANING.get(s)
    if meaning is None and 1 < len(s.split()) <= 12:
        # "हाँ हाँ" and "जी हाँ बिल्कुल" mean yes. "हाँ नहीं" is mixed: ask again.
        found = [m for m in ("yes", "no", "not_sure") if _all_mean(tuple(s.split()), m)]
        meaning = found[0] if len(found) == 1 else None
    return None if meaning == "not_sure" and not allow_not_sure else meaning


# ---------------------------------------------------------------- phone, PIN, choices

_REPEAT = {"double": 2, "triple": 3, normalize("डबल"): 2, normalize("ट्रिपल"): 3}


def _spoken_digits(text: str) -> str:
    """'nine eight double seven' -> '9877'. Unknown words are kept, so the number is refused."""
    out, repeat = [], 1
    for tok in re.sub(r"[\-().,]", " ", normalize(text)).split():
        if tok in _REPEAT and repeat == 1:
            repeat = _REPEAT[tok]
            continue
        n = NUMBER_WORDS.get(tok)
        if n is not None and n < 10:
            tok = str(int(n))
        if repeat > 1 and not re.fullmatch(r"\d", tok):
            return "?"                     # "double 98" is not clear
        out.append(tok * repeat)
        repeat = 1
    return "".join(out) if repeat == 1 else "?"


def parse_phone(text: str) -> str | None:
    digits = _spoken_digits(text)
    if digits.startswith("+91"):
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if re.fullmatch(r"[6-9]\d{9}", digits) else None


def parse_pin(text: str) -> str | None:
    digits = _spoken_digits(text)
    return digits if re.fullmatch(r"[1-9]\d{5}", digits) else None


_GENDER = {
    "female": {"female", "f", "woman", "girl", "lady", "mahila", "ladki", "aurat", "stri",
               "महिला", "लड़की", "औरत", "स्त्री"},
    "male": {"male", "m", "man", "boy", "purush", "ladka", "aadmi", "पुरुष", "लड़का", "आदमी"},
    "other": {"other", "others", "transgender", "anya", "अन्य", "ट्रांसजेंडर"},
}
_GENDER_LOOKUP = {normalize(w): g for g, words in _GENDER.items() for w in words}


def parse_gender(text: str) -> str | None:
    return _GENDER_LOOKUP.get(_phrase(text))


_CATEGORY_LOOKUP = {_phrase(w): c for c, words in {
    "sc": "sc|s c|scheduled caste|एससी|एस सी|अनुसूचित जाति",
    "st": "st|s t|scheduled tribe|एसटी|एस टी|अनुसूचित जनजाति",
    "obc": "obc|o b c|other backward class|ओबीसी|ओ बी सी|अन्य पिछड़ा वर्ग|पिछड़ा वर्ग",
    "ebc": "ebc|e b c|economically backward class|ईबीसी|ई बी सी|आर्थिक रूप से पिछड़ा वर्ग",
    "dnt": "dnt|d n t|denotified tribe|nomadic tribe|डीएनटी|डी एन टी|विमुक्त जनजाति|घुमंतू जनजाति",
    "general": "general|general category|unreserved|जनरल|सामान्य|सामान्य वर्ग",
}.items() for w in words.split("|")}


def parse_category(text: str) -> str | None:
    """Only exact words: अनुसूचित जाति (SC) and अनुसूचित जनजाति (ST) are easy to mix up."""
    return _CATEGORY_LOOKUP.get(_phrase(text))


_YEAR_WORDS = {normalize(w): v for w, v in {
    "first": 1, "1st": 1, "pehla": 1, "pahla": 1, "पहला": 1, "पहले": 1,
    "second": 2, "2nd": 2, "dusra": 2, "doosra": 2, "दूसरा": 2, "दूसरे": 2,
    "third": 3, "3rd": 3, "teesra": 3, "tisra": 3, "तीसरा": 3, "तीसरे": 3,
    "fourth": 4, "4th": 4, "chautha": 4, "चौथा": 4, "चौथे": 4,
    "fifth": 5, "5th": 5, "paanchva": 5, "पांचवां": 5, "पाँचवाँ": 5, "पांचवें": 5,
}.items()}


_YEAR_FILLERS = {normalize(w) for w in "year yr saal sal वर्ष साल में me mein".split()}


def parse_study_year(text: str) -> int | None:
    s = " ".join(t for t in _phrase(text).split() if t not in _YEAR_FILLERS)
    if re.fullmatch(r"[1-5]", s):
        return int(s)
    return _YEAR_WORDS.get(s)


def parse_pass_year(text: str) -> int | None:
    """The year Class 12 was passed. All years before the last choice count as that choice."""
    said = {y for y in map(int, re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", normalize(text)))}
    if len(said) > 1:
        return None                              # "2024 or 2025": ask again
    year = said.pop() if said else None
    if year is None:
        tokens = [t for t in tokenize(normalize(text)) if is_number_token(t)]
        year = _year(tokens) if tokens else None
    return max(year, OLDEST_PASS_YEAR) if year and 1950 <= year <= SESSION_YEAR else None


def parse_text(text: str) -> str | None:
    s = " ".join(text.split())
    return s if 1 <= len(s) <= 200 else None


# ---------------------------------------------------------------- one entry point

ERRORS = {
    "name": {"en": "Please type only the name, using letters.",
             "hi": "कृपया सिर्फ़ नाम लिखें, अक्षरों में।"},
    "date": {"en": "We could not understand this date. Please type day/month/year, like 15/08/2005.",
             "hi": "यह तारीख़ समझ में नहीं आई। कृपया दिन/महीना/साल लिखें, जैसे 15/08/2005।"},
    "amount": {"en": "We could not understand this amount. Please type it like 2.5 lakh or 250000.",
               "hi": "यह रकम समझ में नहीं आई। कृपया ऐसे लिखें: ढाई लाख या 250000।"},
    "phone": {"en": "Please type a 10-digit mobile number.",
              "hi": "कृपया 10 अंकों का मोबाइल नंबर लिखें।"},
    "pin": {"en": "Please type the 6-digit PIN code.",
            "hi": "कृपया 6 अंकों का पिन कोड लिखें।"},
    "yesno3": {"en": "Please answer Yes, No or Not sure.",
               "hi": "कृपया हाँ, नहीं या पता नहीं में जवाब दें।"},
    "yesno": {"en": "Please answer Yes or No.",
              "hi": "कृपया हाँ या नहीं में जवाब दें।"},
    "gender": {"en": "Please choose one of the options.",
               "hi": "कृपया कोई एक विकल्प चुनें।"},
    "category": {"en": "Please choose one of the options.",
                 "hi": "कृपया कोई एक विकल्प चुनें।"},
    "year": {"en": "Please choose the year: 1, 2, 3, 4 or 5.",
             "hi": "कृपया साल चुनें: 1, 2, 3, 4 या 5।"},
    "pass_year": {"en": "Please choose the year you passed Class 12.",
                  "hi": "कृपया कक्षा 12 पास करने का साल चुनें।"},
    "count": {"en": "Please type a number, like 1 or 2.",
              "hi": "कृपया एक संख्या लिखें, जैसे 1 या 2।"},
    "text": {"en": "Please type an answer, or tap Skip.",
             "hi": "कृपया जवाब लिखें, या 'छोड़ें' दबाएँ।"},
}


@dataclass
class ParseResult:
    ok: bool
    value: object = None
    confirm: bool = False          # read it back and ask "Is this right?"
    readback: dict | None = None
    original: str | None = None
    error: dict | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}


def parse_count(text: str) -> int | None:
    n = number_from_tokens(tokenize(normalize(text)))
    return int(n) if n is not None and n == int(n) and 0 <= n <= 20 else None


def parse_answer(qtype: str, text: str, today: date) -> ParseResult:
    fail = ParseResult(ok=False, error=ERRORS[qtype])
    if not text or not text.strip():
        return fail
    if qtype == "amount":
        n = parse_amount(text)
        return fail if n is None else ParseResult(True, n, True, amount_readback(n))
    if qtype == "date":
        d = parse_date(text, today)
        return fail if d is None else ParseResult(True, d.isoformat(), True, date_readback(d))
    if qtype == "name":
        r = parse_name(text)
        if r is None:
            return fail
        return ParseResult(True, r.value, confirm=r.original is not None,
                           readback={"en": r.value, "hi": r.value}, original=r.original)
    if qtype == "text":
        s = parse_text(text)
        latin = text_to_latin(s) if s and _DEVANAGARI.search(s) else None
        if latin and len(latin) <= 200:
            return ParseResult(True, latin, True, {"en": latin, "hi": latin}, original=s)
        return fail if s is None else ParseResult(True, s)
    parsers = {
        "phone": parse_phone,
        "pin": parse_pin,
        "yesno3": lambda t: parse_yes_no(t, allow_not_sure=True),
        "yesno": lambda t: parse_yes_no(t, allow_not_sure=False),
        "gender": parse_gender,
        "category": parse_category,
        "year": parse_study_year,
        "pass_year": parse_pass_year,
        "count": parse_count,
    }
    value = parsers[qtype](text)
    return fail if value is None else ParseResult(True, value)
