"""Suggest an English spelling for a name written in Hindi (Devanagari).

This is only a suggestion. The person always sees it and can correct it
before it is saved. It never changes one name into a different name.
"""

import unicodedata

CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
WITH_NUKTA = {"क": "k", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f", "य": "y"}
VOWELS = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
}
MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e",
}
VIRAMA, ANUSVARA, CHANDRABINDU, VISARGA, NUKTA = "्", "ं", "ँ", "ः", "़"
LABIALS = ("p", "b", "m")


def _units(word: str) -> list[dict] | None:
    """Split a word into syllable units: consonant + vowel (+ nasal)."""
    chars = unicodedata.normalize("NFD", word)
    units: list[dict] = []
    i, n = 0, len(chars)
    while i < n:
        c = chars[i]
        if c in CONSONANTS:
            # ज्ञ is said "gy" (Gyan), not "jn".
            if c == "ज" and chars[i + 1:i + 3] == VIRAMA + "ञ":
                latin, i = "gy", i + 3
            else:
                latin, i = CONSONANTS[c], i + 1
                if i < n and chars[i] == NUKTA:
                    latin, i = WITH_NUKTA.get(c, latin), i + 1
            unit = {"cons": latin, "vowel": "a", "schwa": True, "coda": ""}
            if i < n and chars[i] in MATRAS:
                unit.update(vowel=MATRAS[chars[i]], schwa=False)
                i += 1
            elif i < n and chars[i] == VIRAMA:
                unit.update(vowel=None, schwa=False)
                i += 1
            units.append(unit)
        elif c in VOWELS:
            units.append({"cons": "", "vowel": VOWELS[c], "schwa": False, "coda": ""})
            i += 1
        elif c in (ANUSVARA, CHANDRABINDU) and units:
            units[-1]["coda"] += "N"
            i += 1
        elif c == VISARGA and units:
            units[-1]["coda"] += "h"
            i += 1
        else:
            return None
    return units


def _drop_silent_a(units: list[dict]) -> None:
    """Hindi drops some written 'a' sounds: रमेश is Ramesh, कमला is Kamla."""
    last = len(units) - 1
    for k in range(last, -1, -1):
        u = units[k]
        if not u["schwa"] or u["coda"] or k == 0:
            continue
        prev = units[k - 1]
        if k == last:
            # Keep it after a joined consonant: नरेन्द्र is Narendra.
            if prev["vowel"] is not None:
                u["vowel"] = None
            continue
        nxt = units[k + 1]
        if prev["vowel"] is not None and nxt["cons"] and nxt["vowel"] is not None:
            u["vowel"] = None


def _word_to_latin(word: str) -> str | None:
    units = _units(word)
    if not units:
        return None
    _drop_silent_a(units)
    out = []
    for k, u in enumerate(units):
        out.append(u["cons"] + (u["vowel"] or ""))
        if u["coda"]:
            nxt = units[k + 1]["cons"] if k + 1 < len(units) else ""
            nasal = "m" if nxt.startswith(LABIALS) else "n"
            out.append(u["coda"].replace("N", nasal))
    latin = "".join(out)
    return latin[:1].upper() + latin[1:]


def devanagari_to_latin(text: str) -> str | None:
    """'सुनीता कुमारी' -> 'Sunita Kumari'. None if any part cannot be read."""
    words = []
    for word in text.split():
        latin = _word_to_latin(word.strip(".-"))
        if latin is None:
            return None
        words.append(latin)
    return " ".join(words) if words else None
