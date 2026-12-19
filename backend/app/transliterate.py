"""Suggest an English spelling for a name, college, course or address written in Hindi (Devanagari).

This is only a suggestion. The person always sees it and can correct it
before it is saved. It never changes one name into a different name.
"""

import re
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


# ---------------------------------------------------------------- college, course and address

# English words, short forms and places that Hindi typing writes by sound. Only these exact
# words are replaced. Everything else, such as a person's or a village's name, is spelled out.
_WORDS = {
    # courses and subjects
    "B.Tech": "बीटेक|बी टेक", "M.Tech": "एमटेक|एम टेक", "B.A.": "बीए|बी ए", "M.A.": "एमए|एम ए",
    "B.Sc.": "बीएससी|बी एससी|बी एस सी", "M.Sc.": "एमएससी|एम एससी|एम एस सी",
    "B.Com": "बीकॉम|बी कॉम|बीकाम", "M.Com": "एमकॉम|एम कॉम", "B.Ed": "बीएड|बी एड",
    "BCA": "बीसीए|बी सी ए", "MCA": "एमसीए", "BBA": "बीबीए|बी बी ए", "MBA": "एमबीए|एम बी ए",
    "MBBS": "एमबीबीएस", "BE": "बीई", "LLB": "एलएलबी", "AI": "एआई", "ML": "एमएल", "IT": "आईटी",
    "ITI": "आईटीआई", "IIT": "आईआईटी", "NIT": "एनआईटी", "CSE": "सीएसई", "Diploma": "डिप्लोमा",
    "Honours": "ऑनर्स", "Bachelor": "बैचलर", "Master": "मास्टर", "Degree": "डिग्री",
    "Computer": "कंप्यूटर|कम्प्यूटर|कंप्युटर", "Science": "साइंस|साइन्स", "Sciences": "साइंसेज|साइंसेस",
    "Engineering": "इंजीनियरिंग|इंजिनियरिंग|इन्जीनियरिंग", "Technology": "टेक्नोलॉजी|टेक्नोलोजी|टेक्नॉलजी|टेक्नॉलॉजी",
    "Artificial": "आर्टिफिशियल|आर्टिफिशल", "Intelligence": "इंटेलिजेंस|इंटेलीजेंस|इन्टेलिजेन्स",
    "Machine": "मशीन", "Learning": "लर्निंग", "Data": "डेटा|डाटा", "Information": "इंफॉर्मेशन|इन्फॉर्मेशन|इनफार्मेशन",
    "Mechanical": "मैकेनिकल|मेकैनिकल", "Electrical": "इलेक्ट्रिकल", "Electronics": "इलेक्ट्रॉनिक्स",
    "Communication": "कम्युनिकेशन", "Civil": "सिविल", "Chemical": "केमिकल", "Commerce": "कॉमर्स",
    "Arts": "आर्ट्स", "Physics": "फिजिक्स", "Chemistry": "केमिस्ट्री", "Maths": "मैथ्स", "Biology": "बायोलॉजी",
    "English": "इंग्लिश", "Economics": "इकोनॉमिक्स", "History": "हिस्ट्री", "Nursing": "नर्सिंग",
    "Pharmacy": "फार्मेसी", "Medical": "मेडिकल", "Management": "मैनेजमेंट", "Law": "लॉ",
    # colleges
    "College": "कॉलेज|कालेज", "University": "यूनिवर्सिटी|युनिवर्सिटी", "School": "स्कूल",
    "Institute": "इंस्टिट्यूट|इंस्टीट्यूट|इंस्टीटयूट|इन्स्टिट्यूट|इंस्टिट्युट", "Institution": "इंस्टिट्यूशन|इंस्टीट्यूशन",
    "Academy": "एकेडमी|अकैडमी", "Polytechnic": "पॉलिटेक्निक|पॉलीटेक्निक", "Government": "गवर्नमेंट|गवर्मेंट",
    "National": "नेशनल", "Indian": "इंडियन", "India": "इंडिया", "Women's": "विमेंस", "Girls": "गर्ल्स", "Campus": "कैंपस",
    "SAMPLE": "सैंपल|सैम्पल", "of": "ऑफ|ऑफ्|ऑव|आफ", "and": "एंड|एण्ड|ऐंड", "for": "फॉर", "the": "द",
    # addresses
    "House": "हाउस", "Flat": "फ्लैट", "Number": "नंबर|नम्बर", "Road": "रोड", "Street": "स्ट्रीट", "Sector": "सेक्टर",
    "Block": "ब्लॉक", "Colony": "कॉलोनी|कालोनी", "Nagar": "नगर", "Apartment": "अपार्टमेंट", "Society": "सोसाइटी|सोसायटी",
    "Ward": "वार्ड", "Post": "पोस्ट", "Near": "नियर", "Market": "मार्केट", "Station": "स्टेशन", "Hostel": "हॉस्टल",
    # states and large cities
    "Lucknow": "लखनऊ", "Delhi": "दिल्ली", "New Delhi": "नई दिल्ली", "Mumbai": "मुंबई|मुम्बई", "Kolkata": "कोलकाता",
    "Chennai": "चेन्नई", "Bengaluru": "बेंगलुरु|बेंगलुरू|बंगलुरु", "Bangalore": "बैंगलोर|बंगलौर", "Hyderabad": "हैदराबाद",
    "Pune": "पुणे", "Jaipur": "जयपुर", "Kanpur": "कानपुर", "Varanasi": "वाराणसी", "Prayagraj": "प्रयागराज",
    "Allahabad": "इलाहाबाद", "Patna": "पटना", "Bhopal": "भोपाल", "Indore": "इंदौर", "Ahmedabad": "अहमदाबाद",
    "Surat": "सूरत", "Nagpur": "नागपुर", "Ranchi": "रांची", "Raipur": "रायपुर", "Dehradun": "देहरादून",
    "Chandigarh": "चंडीगढ़", "Noida": "नोएडा", "Gurugram": "गुरुग्राम", "Ghaziabad": "गाजियाबाद", "Agra": "आगरा",
    "Meerut": "मेरठ", "Uttar Pradesh": "उत्तर प्रदेश", "Madhya Pradesh": "मध्य प्रदेश", "Bihar": "बिहार",
    "Rajasthan": "राजस्थान", "Maharashtra": "महाराष्ट्र", "Gujarat": "गुजरात", "Punjab": "पंजाब", "Haryana": "हरियाणा",
    "Jharkhand": "झारखंड|झारखण्ड", "Chhattisgarh": "छत्तीसगढ़", "Uttarakhand": "उत्तराखंड|उत्तराखण्ड",
    "Himachal Pradesh": "हिमाचल प्रदेश", "West Bengal": "पश्चिम बंगाल", "Odisha": "ओडिशा", "Assam": "असम",
    "Karnataka": "कर्नाटक", "Kerala": "केरल", "Tamil Nadu": "तमिलनाडु", "Telangana": "तेलंगाना", "Goa": "गोवा",
    "Andhra Pradesh": "आंध्र प्रदेश", "Jammu": "जम्मू", "Kashmir": "कश्मीर",
}
_JOINERS = dict.fromkeys(map(ord, "\u200b\u200c\u200d"))


def _key(text: str) -> str:
    """The same word typed with or without dots below, or with ँ for ं."""
    s = unicodedata.normalize("NFD", text).replace(NUKTA, "").replace(CHANDRABINDU, ANUSVARA)
    return " ".join(s.split())


_ENGLISH = {_key(h): en for en, spellings in _WORDS.items() for h in spellings.split("|")}
_HINDI_RUN = re.compile(r"[ऀ-ॣॱ-ॿ]+(?: +[ऀ-ॣॱ-ॿ]+)*")


def text_to_latin(text: str) -> str | None:
    """'मणिपाल इंस्टिट्यूट ऑफ़ टेक्नोलॉजी' -> 'Manipal Institute of Technology'.

    English letters, numbers and punctuation stay as they are. None if any
    part cannot be read. Like a name, the result is only a suggestion.
    """
    unread = False

    def run(m: re.Match) -> str:
        nonlocal unread
        words, out, i = m[0].split(), [], 0
        while i < len(words):
            for n in (3, 2, 1):                  # the longest known phrase first
                known = _ENGLISH.get(_key(" ".join(words[i:i + n])))
                if known and i + n <= len(words):
                    out.append(known)
                    i += n
                    break
            else:
                latin = _word_to_latin(words[i])
                unread = unread or latin is None
                out.append(latin or "")
                i += 1
        return " ".join(out)

    s = text.translate(_JOINERS).translate(str.maketrans("०१२३४५६७८९।", "0123456789."))
    s = _HINDI_RUN.sub(run, s)
    return None if unread or not s.strip() else s[:1].upper() + s[1:]
