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

CSSS_INCOME_LIMIT = 450_000
PRAGATI_INCOME_LIMIT = 800_000
PRAGATI_MAX_GIRLS = 2
PENSION_MIN_AGE = 60
PENSION_HIGHER_AGE = 80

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


# ---------------------------------------------------------------- schemes

def rules_csss(p: Profile, raw: dict, today: date) -> list[dict]:
    a = CsssAnswers.model_validate(raw)
    return [
        check_student(p, "This scholarship is only for college students",
                      "यह छात्रवृत्ति सिर्फ़ कॉलेज छात्रों के लिए है"),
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
        check_yes(
            a.other_scholarship, "other_scholarship", "csss.other_scholarship", pass_on="no",
            ok=("No other scholarship or fee waiver", "कोई दूसरी छात्रवृत्ति या फ़ीस माफ़ी नहीं"),
            bad=("You cannot get this together with another scholarship or fee waiver",
                 "दूसरी छात्रवृत्ति या फ़ीस माफ़ी के साथ यह नहीं मिल सकती"),
            ask=("Question left: do you get any other scholarship or fee waiver?",
                 "सवाल बाकी: क्या आपको कोई दूसरी छात्रवृत्ति या फ़ीस माफ़ी मिल रही है?"),
        ),
    ]


def _pragati_year(p: Profile, a: PragatiAnswers) -> dict:
    if p.year is None:
        return _check("year", "unknown", "We need your year of study",
                      "हमें आपकी पढ़ाई का साल चाहिए", needs="year")
    if p.year == 1:
        return _check("year", "pass", "You are in the first year", "आप पहले साल में हैं")
    if p.year == 2:
        return check_yes(
            a.lateral_entry, "year", "pragati.lateral_entry",
            ok=("Second year by lateral entry", "लेटरल एंट्री से दूसरे साल में"),
            bad=("In the second year, only lateral entry students can apply",
                 "दूसरे साल में सिर्फ़ लेटरल एंट्री वाली छात्राएँ आवेदन कर सकती हैं"),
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
        _pragati_year(p, a),
        check_yes(
            a.aicte_approved, "aicte", "pragati.aicte_approved",
            ok=("Your college is AICTE-approved", "आपका कॉलेज AICTE से मान्यता प्राप्त है"),
            bad=("Your college must be AICTE-approved", "कॉलेज का AICTE से मान्यता प्राप्त होना ज़रूरी है"),
            ask=("Question left: is your college AICTE-approved?",
                 "सवाल बाकी: क्या आपका कॉलेज AICTE से मान्यता प्राप्त है?"),
        ),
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


RULES = {"csss": rules_csss, "pragati": rules_pragati, "ignoaps": rules_pension}


def evaluate(scheme_id: str, profile: Profile, answers: dict, today: date) -> dict:
    checks = RULES[scheme_id](profile, answers or {}, today)
    statuses = {c["status"] for c in checks}
    if "fail" in statuses:
        status = "not_eligible"
    elif "unknown" in statuses:
        status = "may_match"
    else:
        status = "may_be_eligible"
    missing = [c["needs"] for c in checks if c["status"] == "unknown"]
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
    return {"results": results, "counts": counts}
