"""Fixed eligibility rules. AI never decides eligibility.

Each scheme gives a list of checks. Each check passes, fails, or is
unknown because an answer is missing or "not sure".

  any check fails        -> "not_eligible"    (does not match)
  else any unknown       -> "may_match"       (May match, a few questions left)
  else                   -> "may_be_eligible" (You may be eligible)

We never say "approved" or "you are eligible": only the official
office can decide that.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .parsing import format_inr
from .questions import OLDEST_PASS_YEAR, SESSION_YEAR

CSSS_INCOME_LIMIT = 450_000
PRAGATI_INCOME_LIMIT = 800_000
PRAGATI_MAX_GIRLS = 2
PRAGATI_MAX_GAP_YEARS = 2    # AICTE guidelines, 11.0 (1)
AICTE_INCOME_LIMIT = 800_000         # Saksham and Swanath
POST_MATRIC_INCOME_LIMIT = 250_000
PENSION_MIN_AGE = 60
PENSION_HIGHER_AGE = 80

# Both are merit-based, and from 2026-27 a student can get only one merit-based
# scholarship (AICTE corrigendum of 18 August 2026, and the notices on the NSP home page).
ONLY_ONE_OF = ("csss", "pragati")
ONLY_ONE_TEXT = {
    "en": "You can get only one of these two: CSSS or Pragati, because both are based on merit.",
    "hi": "CSSS और प्रगति में से सिर्फ़ एक छात्रवृत्ति मिल सकती है, क्योंकि दोनों मेरिट पर आधारित हैं।",
}

YesNoSure = Literal["yes", "no", "not_sure"]


class Profile(BaseModel):
    """Only the profile fields the rules need. Anything else is ignored."""

    model_config = ConfigDict(extra="ignore")
    dob: date | None = None
    gender: Literal["female", "male", "other"] | None = None
    income: int | None = Field(default=None, ge=0)
    bpl: YesNoSure | None = None
    is_student: Literal["yes", "no"] | None = None
    year: int | None = Field(default=None, ge=1, le=6)
    class12_year: int | None = Field(default=None, ge=OLDEST_PASS_YEAR, le=SESSION_YEAR)
    category: Literal["sc", "st", "obc", "ebc", "dnt", "general"] | None = None
    disability: YesNoSure | None = None


class CsssAnswers(BaseModel):
    model_config = ConfigDict(extra="ignore")
    above_80_percentile: YesNoSure | None = None
    regular_degree: YesNoSure | None = None
    other_scholarship: YesNoSure | None = None


class PragatiAnswers(BaseModel):
    model_config = ConfigDict(extra="ignore")
    aicte_approved: YesNoSure | None = None
    lateral_entry: YesNoSure | None = None
    girls_in_family: int | None = Field(default=None, ge=0, le=20)


class AicteAnswers(BaseModel):
    """Saksham and Swanath."""

    model_config = ConfigDict(extra="ignore")
    aicte_approved: YesNoSure | None = None
    lateral_entry: YesNoSure | None = None
    parent_loss: YesNoSure | None = None
    other_scholarship: YesNoSure | None = None


def _check(check_id: str, status: str, en: str, hi: str, needs: str | None = None) -> dict:
    out = {"id": check_id, "status": status, "text": {"en": en, "hi": hi}}
    if needs:
        out["needs"] = needs
    return out


def age_on(dob: date, today: date) -> int:
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


# ---------------------------------------------------------------- shared checks

def check_student(p: Profile, en_fail: str, hi_fail: str) -> dict:
    if p.is_student == "yes":
        return _check("student", "pass", "You are a college student", "आप कॉलेज में पढ़ रहे हैं")
    if p.is_student == "no":
        return _check("student", "fail", en_fail, hi_fail)
    return _check("student", "unknown", "We need to know if you are a student",
                  "हमें जानना है कि आप पढ़ाई कर रहे हैं या नहीं", needs="is_student")


def check_income(p: Profile, limit: int) -> dict:
    lim = format_inr(limit)
    if p.income is None:
        return _check("income", "unknown", "We need your yearly family income",
                      "हमें परिवार की सालाना आय चाहिए", needs="income")
    inc = format_inr(p.income)
    if p.income <= limit:
        return _check("income", "pass",
                      f"Family income Rs {inc} is within the Rs {lim} limit",
                      f"परिवार की आय {inc} रुपये, {lim} रुपये की सीमा के अंदर है")
    return _check("income", "fail",
                  f"Family income Rs {inc} is more than the Rs {lim} limit",
                  f"परिवार की आय {inc} रुपये, {lim} रुपये की सीमा से ज़्यादा है")


def check_yes(answer: str | None, check_id: str, needs: str, ok: tuple, bad: tuple, ask: tuple,
              unsure: tuple | None = None, pass_on: str = "yes") -> dict:
    """A yes/no/not sure scheme question. 'Not sure' is never treated as 'no'."""
    if answer == pass_on:
        return _check(check_id, "pass", *ok)
    if answer in ("yes", "no"):
        return _check(check_id, "fail", *bad)
    if answer == "not_sure" and unsure:
        return _check(check_id, "unknown", *unsure, needs=needs)
    return _check(check_id, "unknown", *ask, needs=needs)


def check_gap(p: Profile, max_gap: int, ok: tuple, bad: tuple) -> dict:
    """Years between passing Class 12 (or the diploma) and joining the course this session."""
    if p.class12_year is None:
        return _check("gap", "unknown", "We need the year you passed Class 12",
                      "हमें आपके कक्षा 12 पास करने का साल चाहिए", needs="class12_year")
    if SESSION_YEAR - p.class12_year <= max_gap:
        return _check("gap", "pass", *ok)
    return _check("gap", "fail", *bad)


ONLY_STUDENTS = ("This scholarship is only for college students", "यह छात्रवृत्ति सिर्फ़ कॉलेज के विद्यार्थियों के लिए है")


# ---------------------------------------------------------------- schemes

def _csss_year(p: Profile) -> list[dict]:
    """New applications: first year only, straight after Class 12 (official FAQ, 1 and 10a)."""
    if p.year is not None and p.year > 1:
        return [_check("year", "fail",
                       "New applications are only for the first year. If you already get this scholarship, "
                       "renew it on the official portal",
                       "नए आवेदन सिर्फ़ पहले साल के लिए हैं। अगर यह छात्रवृत्ति पहले से मिल रही है, "
                       "तो आधिकारिक पोर्टल पर इसे रिन्यू करें")]
    year = (_check("year", "pass", "You are in the first year", "आप पहले साल में हैं") if p.year == 1 else
            _check("year", "unknown", "We need your year of study", "हमें आपकी पढ़ाई का साल चाहिए", needs="year"))
    return [year, check_gap(
        p, 0,
        ok=(f"You passed Class 12 in {SESSION_YEAR}, with no gap", f"आपने {SESSION_YEAR} में कक्षा 12 पास की, बिना गैप के"),
        bad=(f"You must have passed Class 12 in {SESSION_YEAR}. Students who took a gap year cannot apply",
             f"{SESSION_YEAR} में कक्षा 12 पास होना ज़रूरी है। बीच में एक साल का गैप लेने वाले आवेदन नहीं कर सकते"))]


def check_other_scholarship(answer: str | None) -> dict:
    """Welfare scholarships may be allowed from 2026-27, so "yes" means check, not no."""
    if answer == "yes":
        return _check("other_scholarship", "unknown",
                      "Ask the help desk: another merit scholarship or a fee waiver is not allowed with this one, "
                      "but a welfare scholarship may be",
                      "हेल्पडेस्क से पूछें: इसके साथ दूसरी मेरिट छात्रवृत्ति या फ़ीस माफ़ी नहीं मिल सकती, "
                      "लेकिन कल्याण (वेलफ़ेयर) छात्रवृत्ति शायद मिल सकती है")
    return check_yes(
        answer, "other_scholarship", "csss.other_scholarship", pass_on="no",
        ok=("No other scholarship or fee waiver", "कोई दूसरी छात्रवृत्ति या फ़ीस माफ़ी नहीं"),
        bad=("", ""),      # not used: "yes" is handled above
        ask=("Question left: do you get any other scholarship or fee waiver?",
             "सवाल बाकी: क्या आपको कोई दूसरी छात्रवृत्ति या फ़ीस माफ़ी मिल रही है?"),
    )


def rules_csss(p: Profile, raw: dict, today: date) -> list[dict]:
    a = CsssAnswers.model_validate(raw)
    return [
        check_student(p, "This scholarship is only for college students",
                      "यह छात्रवृत्ति सिर्फ़ कॉलेज छात्रों के लिए है"),
        *_csss_year(p),
        check_income(p, CSSS_INCOME_LIMIT),
        check_yes(
            a.above_80_percentile, "percentile", "csss.above_80_percentile",
            ok=("Above the 80th percentile in Class 12", "कक्षा 12 में 80वें पर्सेंटाइल से ऊपर"),
            bad=("You must be above the 80th percentile of your stream in Class 12",
                 "कक्षा 12 में अपनी स्ट्रीम के 80वें पर्सेंटाइल से ऊपर होना ज़रूरी है"),
            ask=("Question left: were you above the 80th percentile in Class 12?",
                 "सवाल बाकी: क्या कक्षा 12 में आप 80वें पर्सेंटाइल से ऊपर थे?"),
            unsure=("Check your board's 80th percentile cut-off (it is not 80% marks)",
                    "अपने बोर्ड का 80वें पर्सेंटाइल का कट-ऑफ़ देखें (यह 80% अंक नहीं है)"),
        ),
        check_yes(
            a.regular_degree, "regular", "csss.regular_degree",
            ok=("Regular degree course", "रेगुलर डिग्री कोर्स"),
            bad=("It must be a regular degree course, not distance or correspondence",
                 "रेगुलर डिग्री कोर्स होना ज़रूरी है, दूरस्थ या पत्राचार नहीं"),
            ask=("Question left: is it a regular degree course?",
                 "सवाल बाकी: क्या यह रेगुलर डिग्री कोर्स है?"),
        ),
        check_other_scholarship(a.other_scholarship),
    ]


def check_aicte(answer: str | None, scheme_id: str) -> dict:
    return check_yes(
        answer, "aicte", f"{scheme_id}.aicte_approved",
        ok=("Your college is AICTE-approved", "आपका कॉलेज AICTE से मान्यता प्राप्त है"),
        bad=("Your college must be AICTE-approved", "कॉलेज का AICTE से मान्यता प्राप्त होना ज़रूरी है"),
        ask=("Question left: is your college AICTE-approved?",
             "सवाल बाकी: क्या आपका कॉलेज AICTE से मान्यता प्राप्त है?"),
    )


def check_new_student(p: Profile, lateral_entry: str | None, scheme_id: str) -> dict:
    """First year, or second year by lateral entry."""
    if p.year is None:
        return _check("year", "unknown", "We need your year of study",
                      "हमें आपकी पढ़ाई का साल चाहिए", needs="year")
    if p.year == 1:
        return _check("year", "pass", "You are in the first year", "आप पहले साल में हैं")
    if p.year == 2:
        return check_yes(
            lateral_entry, "year", f"{scheme_id}.lateral_entry",
            ok=("Second year by lateral entry", "लेटरल एंट्री से दूसरे साल में"),
            bad=("In the second year, only lateral entry students can apply",
                 "दूसरे साल में सिर्फ़ लेटरल एंट्री वाले विद्यार्थी आवेदन कर सकते हैं"),
            ask=("Question left: did you join the second year by lateral entry?",
                 "सवाल बाकी: क्या आपने लेटरल एंट्री से दूसरे साल में दाख़िला लिया?"),
        )
    return _check("year", "fail",
                  "Only for the first year, or the second year by lateral entry",
                  "सिर्फ़ पहले साल के लिए, या लेटरल एंट्री से दूसरे साल के लिए")


def rules_pragati(p: Profile, raw: dict, today: date) -> list[dict]:
    a = PragatiAnswers.model_validate(raw)
    if p.gender == "female":
        gender = _check("gender", "pass", "You are a girl student", "आप छात्रा हैं")
    elif p.gender in ("male", "other"):
        gender = _check("gender", "fail", "This scholarship is only for girls",
                        "यह छात्रवृत्ति सिर्फ़ लड़कियों के लिए है")
    else:
        gender = _check("gender", "unknown", "We need to know your gender",
                        "हमें आपका लिंग जानना है", needs="gender")

    if a.girls_in_family is None:
        girls = _check("girls", "unknown",
                       "Question left: how many girls in your family get this scholarship?",
                       "सवाल बाकी: आपके परिवार की कितनी लड़कियों को यह छात्रवृत्ति मिल रही है?",
                       needs="pragati.girls_in_family")
    elif a.girls_in_family <= PRAGATI_MAX_GIRLS:
        girls = _check("girls", "pass", "Not more than two girls in the family",
                       "परिवार में दो से ज़्यादा लड़कियाँ नहीं")
    else:
        girls = _check("girls", "fail", "At most two girls in one family can get it",
                       "एक परिवार की ज़्यादा से ज़्यादा दो लड़कियों को मिल सकती है")

    return [
        check_student(p, "This scholarship is only for college students",
                      "यह छात्रवृत्ति सिर्फ़ कॉलेज छात्राओं के लिए है"),
        gender,
        check_income(p, PRAGATI_INCOME_LIMIT),
        check_new_student(p, a.lateral_entry, "pragati"),
        # Students past the second year already do not match, so the gap says nothing more.
        *([] if p.year is not None and p.year > 2 else [check_gap(
            p, PRAGATI_MAX_GAP_YEARS,
            ok=("Not more than 2 years between passing and joining", "पास होने और दाख़िले के बीच 2 साल से ज़्यादा का गैप नहीं"),
            bad=("There can be at most 2 years between passing Class 12 (or a diploma) and joining",
                 "कक्षा 12 (या डिप्लोमा) पास करने और दाख़िले के बीच ज़्यादा से ज़्यादा 2 साल का गैप हो सकता है"))]),
        check_aicte(a.aicte_approved, "pragati"),
        girls,
    ]


def rules_pension(p: Profile, raw: dict, today: date) -> list[dict]:
    if p.dob is None:
        age = _check("age", "unknown", "We need your date of birth",
                     "हमें आपकी जन्म तिथि चाहिए", needs="dob")
    else:
        years = age_on(p.dob, today)
        if years >= PENSION_HIGHER_AGE:
            age = _check("age", "pass", f"You are {years} years old (Rs 500 a month from age 80)",
                         f"आपकी उम्र {years} साल है (80 साल से 500 रुपये महीना)")
        elif years >= PENSION_MIN_AGE:
            age = _check("age", "pass", f"You are {years} years old (60 or above)",
                         f"आपकी उम्र {years} साल है (60 या उससे ज़्यादा)")
        else:
            age = _check("age", "fail", f"You are {years}. This pension is for people aged 60 or above",
                         f"आपकी उम्र {years} साल है। यह पेंशन 60 साल या उससे ज़्यादा उम्र के लिए है")
    bpl = check_yes(
        p.bpl, "bpl", "bpl",
        ok=("Your family is below the poverty line (BPL)", "आपका परिवार गरीबी रेखा से नीचे (BPL) है"),
        bad=("Only for families below the poverty line (BPL)",
             "सिर्फ़ गरीबी रेखा से नीचे (BPL) वाले परिवारों के लिए"),
        ask=("We need to know if your family is BPL", "हमें जानना है कि आपका परिवार BPL है या नहीं"),
        unsure=("Check if your family has a BPL card", "देखें कि आपके परिवार के पास BPL कार्ड है या नहीं"),
    )
    return [age, bpl]


def rules_saksham(p: Profile, raw: dict, today: date) -> list[dict]:
    a = AicteAnswers.model_validate(raw)
    return [
        check_student(p, *ONLY_STUDENTS),
        check_yes(
            p.disability, "disability", "disability",
            ok=("You have a disability of 40% or more", "आपको 40% या उससे ज़्यादा दिव्यांगता है"),
            bad=("Only for students with a disability of 40% or more",
                 "सिर्फ़ 40% या उससे ज़्यादा दिव्यांगता वाले विद्यार्थियों के लिए"),
            ask=("We need to know if you have a disability of 40% or more",
                 "हमें जानना है कि आपको 40% या उससे ज़्यादा दिव्यांगता है या नहीं"),
            unsure=("Check the percentage on your disability certificate",
                    "अपने दिव्यांगता प्रमाण पत्र पर प्रतिशत देखें"),
        ),
        check_income(p, AICTE_INCOME_LIMIT),
        check_new_student(p, a.lateral_entry, "saksham"),
        check_aicte(a.aicte_approved, "saksham"),
    ]


def rules_swanath(p: Profile, raw: dict, today: date) -> list[dict]:
    a = AicteAnswers.model_validate(raw)
    return [
        check_student(p, *ONLY_STUDENTS),
        check_yes(
            a.parent_loss, "parent_loss", "swanath.parent_loss",
            ok=("You are an orphan, lost a parent to Covid-19, or are a martyr's child",
                "आप अनाथ हैं, कोविड-19 में माता-पिता को खोया है, या शहीद की संतान हैं"),
            bad=("Only for orphans, students who lost a parent to Covid-19, and children of martyrs",
                 "सिर्फ़ अनाथ, कोविड-19 में माता-पिता खोने वाले, या शहीदों की संतान के लिए"),
            ask=("Question left: are you an orphan, did you lose a parent to Covid-19, or are you a martyr's child?",
                 "सवाल बाकी: क्या आप अनाथ हैं, कोविड-19 में माता-पिता को खोया है, या शहीद की संतान हैं?"),
        ),
        check_income(p, AICTE_INCOME_LIMIT),
        check_aicte(a.aicte_approved, "swanath"),
        check_yes(
            a.other_scholarship, "other_scholarship", "swanath.other_scholarship", pass_on="no",
            ok=("No other scholarship", "कोई दूसरी छात्रवृत्ति नहीं"),
            bad=("Not for students who already get another government scholarship",
                 "जिन्हें पहले से दूसरी सरकारी छात्रवृत्ति मिल रही है, उनके लिए नहीं"),
            ask=("Question left: do you get any other scholarship?",
                 "सवाल बाकी: क्या आपको कोई दूसरी छात्रवृत्ति मिल रही है?"),
        ),
    ]


def _post_matric(categories: tuple[str, ...], en: str, hi: str):
    def rules(p: Profile, raw: dict, today: date) -> list[dict]:
        if p.category is None:
            category = _check("category", "unknown", "We need to know your category",
                              "हमें आपका वर्ग जानना है", needs="category")
        elif p.category in categories:
            category = _check("category", "pass", f"You are in the {p.category.upper()} category",
                              f"आप {p.category.upper()} वर्ग से हैं")
        else:
            category = _check("category", "fail", f"Only for {en} students", f"सिर्फ़ {hi} विद्यार्थियों के लिए")
        return [check_student(p, *ONLY_STUDENTS), category, check_income(p, POST_MATRIC_INCOME_LIMIT)]

    return rules


RULES = {
    "csss": rules_csss, "pragati": rules_pragati, "ignoaps": rules_pension,
    "pms-sc": _post_matric(("sc",), "SC", "SC"),
    "pms-st": _post_matric(("st",), "ST", "ST"),
    "pms-obc": _post_matric(("obc", "ebc", "dnt"), "OBC, EBC and DNT", "OBC, EBC और DNT"),
    "saksham": rules_saksham, "swanath": rules_swanath,
}


def evaluate(scheme_id: str, profile: Profile, answers: dict, today: date) -> dict:
    checks = RULES[scheme_id](profile, answers or {}, today)
    statuses = {c["status"] for c in checks}
    if "fail" in statuses:
        status = "not_eligible"
    elif "unknown" in statuses:
        status = "may_match"
    else:
        status = "may_be_eligible"
    missing = [c["needs"] for c in checks if c["status"] == "unknown" and "needs" in c]
    return {"scheme_id": scheme_id, "status": status, "checks": checks,
            "missing": missing, "questions_left": len(missing)}


def match_all(scheme_ids: list[str], profile: dict, scheme_answers: dict, today: date) -> dict:
    p = Profile.model_validate(profile or {})
    results = [evaluate(sid, p, (scheme_answers or {}).get(sid, {}), today)
               for sid in scheme_ids if sid in RULES]
    counts = {"may_be_eligible": 0, "may_match": 0, "not_eligible": 0}
    for r in results:
        counts[r["status"]] += 1
    counts["total"] = len(results)
    possible = {r["scheme_id"] for r in results if r["status"] != "not_eligible"}
    only_one = ONLY_ONE_TEXT if possible.issuperset(ONLY_ONE_OF) else None
    return {"results": results, "counts": counts, "only_one": only_one}
