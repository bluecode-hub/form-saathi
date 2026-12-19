"""Answer parsing. All people and numbers here are made up."""

from datetime import date

import pytest

from app.parsing import (
    format_inr, parse_amount, parse_answer, parse_date, parse_gender, parse_name,
    parse_phone, parse_pin, parse_study_year, parse_yes_no,
)
from app.transliterate import devanagari_to_latin

TODAY = date(2026, 12, 17)


# ---------------------------------------------------------------- amounts

@pytest.mark.parametrize("text, expected", [
    ("ढाई लाख", 250_000),
    ("डेढ़ लाख", 150_000),
    ("डेढ लाख", 150_000),
    ("do lakh 40 hazar", 240_000),
    ("2.5 lakh", 250_000),
    ("2.5lakh", 250_000),
    ("Rs 2,50,000", 250_000),
    ("₹1,80,000", 180_000),
    ("250000", 250_000),
    ("१८००००", 180_000),
    ("1.8 lakh", 180_000),
    ("दो लाख चालीस हज़ार", 240_000),
    ("दो लाख चालीस हजार रुपये", 240_000),
    ("सवा लाख", 125_000),
    ("सवा दो लाख", 225_000),
    ("साढ़े तीन लाख", 350_000),
    ("पौने दो लाख", 175_000),
    ("dhai lakh", 250_000),
    ("sawa lakh rupaye", 125_000),
    ("1 lakh 80 thousand", 180_000),
    ("one lakh eighty thousand", 180_000),
    ("four lakh fifty thousand", 450_000),
    ("240k", 240_000),
    ("50 hazar", 50_000),
    ("do sau", 200),
    ("pachas hazar", 50_000),
    ("Rs 2.5 lakh per year", 250_000),
    ("0", 0),
])
def test_amounts_understood(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize("text", [
    "",
    "bahut",                # not a number
    "around 2 lakh",        # unknown word: ask again, never guess
    "lakh",                 # how many lakh?
    "ek do",                # two numbers side by side
    "2.5",                  # 2.5 rupees? ask again
    "2 2 lakh",
    "hazar lakh",
    "thousand lakh",        # wrong order
    "पता नहीं",
    "-5000",
])
def test_unclear_amounts_are_rejected(text):
    assert parse_amount(text) is None


def test_indian_number_format():
    assert format_inr(250000) == "2,50,000"
    assert format_inr(4500000) == "45,00,000"
    assert format_inr(999) == "999"
    assert format_inr(1000) == "1,000"


def test_amount_is_always_read_back():
    r = parse_answer("amount", "ढाई लाख", TODAY)
    assert r.ok and r.value == 250_000 and r.confirm
    assert r.readback == {"en": "Rs 2,50,000 (2.5 lakh)", "hi": "2,50,000 रुपये (2.5 लाख)"}


# ---------------------------------------------------------------- dates

@pytest.mark.parametrize("text, expected", [
    ("15/08/2005", date(2005, 8, 15)),
    ("15-08-2005", date(2005, 8, 15)),
    ("15.8.2005", date(2005, 8, 15)),
    ("05/08/2005", date(2005, 8, 5)),   # day first: 5 August, not 8 May
    ("15 अगस्त 2005", date(2005, 8, 15)),
    ("१५ अगस्त २००५", date(2005, 8, 15)),
    ("15 August 2005", date(2005, 8, 15)),
    ("15th of August 2005", date(2005, 8, 15)),
    ("15 aug 2005", date(2005, 8, 15)),
    ("August 15 2005", date(2005, 8, 15)),
    ("पंद्रह अगस्त दो हज़ार पांच", date(2005, 8, 15)),
    ("2 फ़रवरी 1960", date(1960, 2, 2)),
    ("2 फरवरी 1960", date(1960, 2, 2)),
    ("2005-08-15", date(2005, 8, 15)),
])
def test_dates_understood(text, expected):
    assert parse_date(text, TODAY) == expected


@pytest.mark.parametrize("text", [
    "31/02/2005",       # no such day
    "15/08/05",         # two-digit year: ask again
    "15/13/2005",
    "15/08/2030",       # in the future
    "15 August",        # no year
    "August 2005",      # no day
    "kal",
    "",
])
def test_unclear_dates_are_rejected(text):
    assert parse_date(text, TODAY) is None


def test_date_read_back_in_both_languages():
    r = parse_answer("date", "15/08/2005", TODAY)
    assert r.confirm and r.value == "2005-08-15"
    assert r.readback == {"en": "15 August 2005", "hi": "15 अगस्त 2005"}


# ---------------------------------------------------------------- names

def test_hindi_sentence_gives_name_in_english_letters():
    r = parse_name("मेरा नाम सुनीता कुमारी है")
    assert r.value == "Sunita Kumari"
    assert r.original == "सुनीता कुमारी"


def test_hindi_name_needs_confirmation():
    r = parse_answer("name", "मेरा नाम सुनीता कुमारी है।", TODAY)
    assert r.ok and r.confirm and r.value == "Sunita Kumari"


@pytest.mark.parametrize("text, expected", [
    ("Sunita Kumari", "Sunita Kumari"),
    ("sunita kumari", "Sunita Kumari"),
    ("SUNITA KUMARI", "Sunita Kumari"),
    ("my name is sunita kumari", "Sunita Kumari"),
    ("mera naam Sunita Kumari hai", "Sunita Kumari"),
    ("My father's name is Ramesh Kumar", "Ramesh Kumar"),
    ("mere papa ka naam ramesh kumar hai", "Ramesh Kumar"),
    ("मेरे पिता का नाम रमेश कुमार है", "Ramesh Kumar"),
    ("D'Souza", "D'Souza"),
])
def test_names_understood(text, expected):
    assert parse_name(text).value == expected


def test_similar_names_are_never_swapped():
    assert parse_name("Ramesh").value == "Ramesh"
    assert parse_name("Rakesh").value == "Rakesh"
    assert parse_name("रमेश").value == "Ramesh"
    assert parse_name("राकेश").value == "Rakesh"
    # Typed English spelling is kept exactly as typed (apart from capitals).
    assert parse_name("Sunitha").value == "Sunitha"


@pytest.mark.parametrize("text", ["", "12345", "Sunita 2", "मेरा नाम", "a" * 70])
def test_bad_names_are_rejected(text):
    assert parse_name(text) is None


@pytest.mark.parametrize("hindi, latin", [
    ("कमला", "Kamla"),
    ("अजय", "Ajay"),
    ("नरेंद्र", "Narendra"),
    ("प्रकाश", "Prakash"),
    ("लक्ष्मी", "Lakshmi"),
    ("राजकुमार", "Rajkumar"),
    ("संजय", "Sanjay"),
    ("शर्मा", "Sharma"),
    ("आरती", "Arti"),
    ("मनोहर", "Manohar"),
])
def test_hindi_spelling_suggestions(hindi, latin):
    assert devanagari_to_latin(hindi) == latin


# ---------------------------------------------------------------- yes / no / not sure

@pytest.mark.parametrize("text, expected", [
    ("yes", "yes"), ("Haan", "yes"), ("हाँ", "yes"), ("हां", "yes"), ("जी हाँ", "yes"),
    ("no", "no"), ("nahi", "no"), ("नहीं", "no"), ("ना", "no"),
    ("पता नहीं", "not_sure"), ("pata nahi", "not_sure"), ("not sure", "not_sure"),
    ("I don't know", "not_sure"), ("मालूम नहीं", "not_sure"), ("not_sure", "not_sure"),
])
def test_yes_no_not_sure(text, expected):
    assert parse_yes_no(text) == expected


def test_not_sure_is_never_no():
    assert parse_yes_no("पता नहीं") != "no"
    assert parse_yes_no("pata nahi") != "no"


def test_not_sure_rejected_when_only_yes_or_no_allowed():
    assert parse_yes_no("पता नहीं", allow_not_sure=False) is None
    assert parse_answer("yesno", "पता नहीं", TODAY).ok is False


def test_unclear_yes_no_is_rejected():
    assert parse_yes_no("maybe yes maybe no") is None
    assert parse_yes_no("hmm") is None


# ---------------------------------------------------------------- phone, PIN, others

@pytest.mark.parametrize("text, expected", [
    ("9876543210", "9876543210"),
    ("98765 43210", "9876543210"),
    ("+91 98765-43210", "9876543210"),
    ("09876543210", "9876543210"),
    ("९८७६५४३२१०", "9876543210"),
    ("12345", None),
    ("1234567890", None),       # Indian mobiles start with 6-9
    ("98765432101", None),
])
def test_phone(text, expected):
    assert parse_phone(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("110001", "110001"), ("110 001", "110001"), ("012345", None), ("11001", None), ("1100011", None),
])
def test_pin(text, expected):
    assert parse_pin(text) == expected


def test_gender_and_study_year():
    assert parse_gender("महिला") == "female"
    assert parse_gender("ladki") == "female"
    assert parse_gender("male") == "male"
    assert parse_gender("xyz") is None
    assert parse_study_year("1") == 1
    assert parse_study_year("second year") == 2
    assert parse_study_year("दूसरा साल") == 2
    assert parse_study_year("7") is None


def test_errors_are_in_both_languages():
    r = parse_answer("amount", "bahut", TODAY)
    assert not r.ok
    assert r.error["en"] and r.error["hi"]


@pytest.mark.parametrize("text, year", [
    ("2026", 2026), ("2025 में", 2025), ("I passed in 2024", 2024), ("twenty twenty five", 2025),
    ("दो हज़ार पच्चीस", 2025), ("two thousand twenty six", 2026),
    ("2023 or earlier", 2023), ("2019", 2023),                        # "2023 or earlier"
    ("2027", None), ("2024 or 2025", None), ("last year", None), ("25", None), ("", None),
])
def test_year_of_passing_class_12(text, year):
    r = parse_answer("pass_year", text, date(2026, 12, 18))
    assert (r.value if r.ok else None) == year


# ---------------------------------------------------------------- college, course and address in Hindi

@pytest.mark.parametrize("text, expected", [
    ("मणिपाल इंस्टिट्यूट ऑफ़ टेक्नोलॉजी", "Manipal Institute of Technology"),
    ("मणिपाल इंस्टीट्यूट ऑफ टेक्नोलॉजी", "Manipal Institute of Technology"),
    ("कंप्यूटर साइंस इंजीनियरिंग आर्टिफिशियल इंटेलिजेंस एंड मशीन लर्निंग",
     "Computer Science Engineering Artificial Intelligence and Machine Learning"),
    ("बी टेक कंप्यूटर साइंस", "B.Tech Computer Science"),
    ("B.Tech कंप्यूटर साइंस", "B.Tech Computer Science"),
    ("मकान ४, गली 2, लखनऊ, उत्तर प्रदेश।", "Makan 4, Gali 2, Lucknow, Uttar Pradesh."),
])
def test_hindi_text_gets_an_english_spelling_to_confirm(text, expected):
    r = parse_answer("text", text, date(2026, 12, 19))
    assert (r.value, r.confirm, r.original) == (expected, True, text)


def test_english_text_is_kept_as_it_is():
    r = parse_answer("text", "SAMPLE House 4, Lucknow", date(2026, 12, 19))
    assert (r.value, r.confirm, r.original) == ("SAMPLE House 4, Lucknow", False, None)


def test_similar_names_stay_different_in_an_address():
    a, b = (parse_answer("text", f"{n} नगर", date(2026, 12, 19)).value for n in ("रमेश", "राकेश"))
    assert (a, b) == ("Ramesh Nagar", "Rakesh Nagar")


def test_hindi_text_that_cannot_be_spelled_out_is_kept_not_guessed():
    r = parse_answer("text", "ॐ कॉलेज", date(2026, 12, 19))
    assert (r.value, r.confirm) == ("ॐ कॉलेज", False)


# ---------------------------------------------------------------- category

@pytest.mark.parametrize("text, expected", [
    ("SC", "sc"), ("एससी", "sc"), ("अनुसूचित जाति", "sc"), ("अनुसूचित जनजाति", "st"), ("एस टी", "st"),
    ("ओबीसी", "obc"), ("सामान्य", "general"), ("जाति", None), ("sc or st", None),
])
def test_category(text, expected):
    assert parse_answer("category", text, TODAY).value == expected
