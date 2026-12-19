"""Fixed rules for the extra schemes from the dataset, written from each "Who can apply" text.

No AI decides here. A rule only says what the profile can answer: age, income,
BPL, gender, category, disability, studies and (from the PIN code) the state.
Every other point in the text is listed in "ask", by its place in the text
(0 is the first), and shown to the person to check for themselves.
"""

from dataclasses import dataclass
from datetime import date

from .browse import STATES_HI, BrowseScheme
from .eligibility import Profile, _check, age_on
from .parsing import format_inr
from .pincode import states_of

NORTH_EAST = ("Arunachal Pradesh", "Assam", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Sikkim", "Tripura")
CATEGORY = {"sc": ("SC", "SC"), "st": ("ST", "ST"), "obc": ("OBC", "OBC"), "ebc": ("EBC", "EBC"),
            "dnt": ("DNT", "DNT"), "general": ("General", "सामान्य")}
SCHOOL_MAX_AGE, STUDENT_MAX_AGE = 20, 25      # someone older who is not in college is not asked about school schemes


@dataclass(frozen=True)
class Rule:
    age: int | tuple[int, int] | None = None  # lowest age, or (women, men)
    max_age: int | None = None
    income: int | None = None                 # the most allowed in a year
    under: bool = False                       # "less than" the limit, not "up to"
    own: bool = False                         # the limit is for the person's own income, and we know only the family's
    bpl: bool = False
    bpl_or_income: bool = False               # either one is enough
    gender: str | None = None
    cat: tuple[str, ...] = ()
    disability: bool = False
    minority: bool = False
    level: str | None = None                  # "college", "school" or "any" student
    states: tuple[str, ...] = ()              # if the dataset left the state out
    ask: tuple[int, ...] = ()                 # points to check for yourself
    special: bool = False                     # only for a small group: one trade, one school, one illness


def O(age=60, **k): return Rule(age=age, **k)
def C(**k): return Rule(level="college", **k)
def S(**k): return Rule(level="school", **k)
def A(**k): return Rule(level="any", **k)


RULES: dict[str, Rule] = {
    # ---- older people
    "pm-sym": Rule(age=18, max_age=40, income=180_000, own=True, ask=(0, 5, 6), special=True),
    "pmkmdy": Rule(age=18, max_age=40, ask=(0, 1, 3), special=True),
    "anioaas": O(income=48_000, ask=(0, 3)),
    "ioap": O(65, bpl=True, ask=(2, 3, 5, 6, 7)),
    "ioap-u": O(65, bpl=True, ask=(1, 3, 5)),
    "sstsc": O(ask=(1,)),
    "sasss": O(income=300_000, ask=(0,)),
    "oapsapbandocwwb": O(ask=(1, 2, 3), special=True),
    "oah": O(income=60_000, under=True, bpl_or_income=True),
    "mvpy-bihar": O(ask=(2, 3)),
    "ignoapsb": O(bpl=True, ask=(4,)),
    "oapc": O(income=150_000, ask=(1,)),
    "ignoapsch": O(bpl=True, ask=(4,)),
    "psoap": O(income=150_000, ask=(3,)),
    "oaa": O(income=100_000, under=True, ask=(1,)),
    "fadedp": O(45, income=150_000, ask=(0, 1, 2, 3)),
    "ops": O(income=35_000),
    "isss-oap": O((55, 60), income=75_000, under=True, own=True, bpl_or_income=True),
    "ignoapsjak": O(bpl=True),
    "mrbpy": O(ask=(3, 4, 5, 6)),
    "vspgsc": O(bpl=True, ask=(3,), special=True),
    "mspadsc": O(bpl=True, ask=(3, 4), special=True),
    "isssoap": O((55, 60), bpl=True, ask=(3,)),
    "oaspsl": O(income=18_000, own=True, ask=(3, 4)),
    "ignvpy": O(bpl=True),
    "sssvpy": O(ask=(2,)),
    "sssvamnapy": O(ask=(1, 2), special=True),
    "igoapsm": O(65, bpl=True, ask=(3,)),
    "pbbwc60y": O(ask=(0, 1), special=True),
    "ssch": O(ask=(2,)),
    "hiai": O(ask=(0, 2)),
    "oadp": O((18, 55), ask=(0, 1, 2, 3, 4)),
    "fdbcsc": O(ask=(2,)),
    "faoapstbc": O(ask=(2, 3), special=True),
    "gfaffeoadp": Rule(ask=(0,), special=True),
    "oapsp": O((58, 65), income=60_000, own=True, ask=(5, 6, 7, 8)),
    "oapspbocwwb": Rule(age=18, max_age=60, income=180_000, own=True, ask=(1, 3, 5, 6, 7), special=True),
    "ignoapsp": O(bpl=True, ask=(3,)),
    "cbtfw60ya-p": O(gender="female"),
    "mvspy": O((55, 58), income=48_000, under=True, own=True, bpl_or_income=True),
    "slesvkspy": O((55, 58), ask=(1,), special=True),
    "ignoapstn": O(bpl=True, ask=(0,)),
    "oapsucmupt": O(ask=(0, 2, 3), special=True),
    "oap": O(income=48_000, bpl_or_income=True, ask=(3,)),
    "ogoaih": O(ask=(4,)),
    "oapcwcsf": O(65, ask=(0,), special=True),
    "oapcwcs": O(ask=(0,), special=True),
    "oapwb": O(55, income=12_000, own=True, ask=(1, 2, 4, 5)),
    "jjoaps": O(cat=("st",), ask=(3, 4)),
    "obs": O(cat=("sc",), ask=(3, 4)),
    "olahwucf": O(ask=(2, 3, 4, 5, 6, 7, 8), special=True),
    # ---- students, all of India
    "pmrs": S(states=("Uttar Pradesh",), income=200_000, ask=(2,)),
    "nmmss": S(ask=(2,)),
    "nsfpgs": C(max_age=29, ask=(0, 1, 2, 4, 5)),
    "pmsssc": S(ask=(1, 2)),
    "iu-sss-ner": C(states=NORTH_EAST, ask=(5,)),
    "pmssrpf": C(ask=(0, 1, 2, 3), special=True),
    "pmyasasvipmsobcebcdnts": S(income=250_000, cat=("obc", "ebc", "dnt"), ask=(2,)),
    "psgs-dip": C(gender="female", income=800_000, ask=(0,)),
    "pgssgategpatqsaicte": C(ask=(0, 1, 3), special=True),
    "pgspcscstc": C(cat=("sc", "st"), ask=(0, 2)),
    "sak-dip": C(disability=True, income=800_000, ask=(0,)),
    "icar-pms-scstc": C(cat=("sc", "st"), ask=(2,)),
    "pmsswsutpp": C(ask=(0, 2), special=True),
    "shreyas": C(cat=("obc",), ask=(1, 2), special=True),
    "nfandshests": C(cat=("st",), max_age=36, ask=(4, 6)),
    "pmsswwcpfp": C(ask=(1, 2, 3, 4), special=True),
    "csspostmsossi": C(cat=("obc",), ask=(2, 3)),
    "pgsgategpatqspmtmempugc": C(ask=(0, 1), special=True),
    "pmsswcapfar": C(ask=(0, 2), special=True),
    "necms": C(states=NORTH_EAST, ask=(1, 3, 5)),
    "csspremsobcsi": S(cat=("obc",), income=250_000, ask=(1, 3)),
    "pre-sc": S(cat=("sc",), income=250_000, ask=(1,)),
    "mcms-ugsvb-aass": C(income=100_000, ask=(2, 4)),
    "pmscteoicphh": S(ask=(0, 1, 2, 3), special=True),
    "dacsspostmsebcs": C(cat=("ebc", "general"), ask=(1,)),
    # ---- students, one state
    "sgassobcaniphsaislecxixii": C(cat=("obc",), ask=(0, 1)),
    "sgassbstaniphsaip-sscp10p2c": C(cat=("st",), ask=(0, 1)),
    "pscbocw": A(ask=(0, 1, 2, 3), special=True),
    "sasstsap": C(cat=("st",)),
    "cms-g": C(ask=(0, 2, 3)),
    "pmpms": A(income=500_000, ask=(1,), special=True),
    "sshspms": C(income=500_000, ask=(1, 2), special=True),
    "pmssb": C(cat=("ebc", "obc"), income=300_000, ask=(0,)),
    "pmsscstb": C(cat=("sc", "st"), income=300_000, ask=(2,)),
    "swbcbocwwb": A(ask=(0, 1), special=True),
    "nsych": A(ask=(1, 5), special=True),
    "dssmp": C(disability=True, ask=(4,)),
    "bplscs": C(bpl=True, ask=(0, 2, 3, 4)),
    "pmsfssd": C(cat=("sc",), income=250_000, ask=(3, 4)),
    "smstomsssfc": S(ask=(0, 3)),
    "smssssictpi": A(ask=(1, 4, 5)),
    "ggssnc-goa": A(ask=(0, 1, 2, 3), special=True),
    "kkn-si": C(income=200_000, ask=(1, 3, 5), special=True),
    "mbssds": A(ask=(0, 1, 4, 5), special=True),
    "fssg": A(income=250_000, ask=(0, 1)),
    "stdsuk": A(disability=True, ask=(2, 3)),
    "agsg": Rule(cat=("st",), ask=(1, 2, 3, 4), special=True),
    "eees": S(ask=(0, 1, 2, 3)),
    "smcsugpg": C(ask=(2, 3, 5)),
    "hpms": C(minority=True),
    "svucy": A(cat=("general",), ask=(2, 3, 5)),
    "ssstss": S(ask=(0,), special=True),
    "hpsjmmssgs": S(ask=(0,)),
    "wfctnsjkbocwwb": S(ask=(5, 6), special=True),
    "vcy": C(max_age=40, ask=(0,)),
    "mmsfs": C(gender="female", income=800_000, ask=(2, 3, 4), special=True),
    "jsscpmss-1": S(cat=("sc",), ask=(3, 4)),
    "msk": S(income=250_000, ask=(1, 2, 3)),
    "mtskrl": C(minority=True, income=800_000, under=True, bpl_or_income=True, ask=(2, 3)),
    "apjkrl": C(minority=True),
    "ssmp": A(ask=(0, 1, 2, 3, 4, 5), special=True),
    "pks": C(gender="female", bpl=True, ask=(2,)),
    "nss": C(ask=(0, 3), special=True),
    "tfefvs": C(cat=("dnt",), income=450_000, ask=(1,)),
    "rcsmms": S(cat=("sc",), ask=(1, 2)),
    "sheambgoc": C(income=800_000, under=True, ask=(1, 2, 3, 4), special=True),
    "bas": A(ask=(0, 1), special=True),
    "cmss": C(ask=(2, 3, 4)),
    "sosfss": S(income=96_000, under=True, ask=(0, 1, 2), special=True),
    "pmms": C(ask=(1, 2)),
    "hssm": A(disability=True, bpl=True, ask=(2,)),
    "sssscm": S(ask=(1, 2, 3, 5, 6), special=True),
    "shs": C(ask=(1, 3), special=True),
    "nsms": C(ask=(1, 2)),
    "nsbgs": C(cat=("st", "general"), ask=(2, 3, 4)),
    "kalias": C(ask=(0, 1, 2), special=True),
    "bs": A(disability=True, income=60_000, ask=(2, 3)),
    "sfgcs": A(gender="female", ask=(3,)),
    "ciwesm-as": A(ask=(0, 1, 2, 3, 4), special=True),
    "grsscgs": S(cat=("sc",), gender="female", income=24_000, ask=(1, 2)),
    "rtfwesw-sw": A(ask=(0, 1), special=True),
    "sspboceeb": A(ask=(1, 3), special=True),
    "ssds-punjab": A(disability=True, income=60_000, ask=(2,)),
    "assgsdra": A(disability=True, gender="female", income=60_000, ask=(0, 2)),
    "usr": C(ask=(1, 3, 5), special=True),
    "ssfsap": A(disability=True, income=200_000, ask=(5, 6)),
    "ais-sc": C(cat=("sc",), ask=(0, 1, 2, 3, 4, 5), special=True),
    "hcmmsss": S(ask=(1,)),
    "sgssds": A(disability=True, ask=(2, 3, 4)),
    "pmstn": S(cat=("obc", "dnt"), ask=(3, 4, 5)),
    "pmsp": S(cat=("obc", "dnt"), ask=(3, 4, 5)),
    "fesftydpc": C(cat=("obc", "dnt"), income=100_000, ask=(3, 5)),
    "obcpms": S(age=12, max_age=20, cat=("obc",), income=200_000, ask=(2, 5)),
    "gpmsup": S(age=12, max_age=20, cat=("general",), income=250_000, ask=(2, 5)),
    "pmcup": S(cat=("sc", "st"), ask=(0, 1)),
    "ssduk": C(disability=True, income=800_000),
    "macuk": C(ask=(0, 1), special=True),
    "sssuk": C(income=800_000, ask=(2,)),
    "svmcms": A(),
}

# Not matched: this text is about organisations that run homes, not about who can live there.
NOT_MATCHED = {"avyay-napsc-hssc"}


# ---------------------------------------------------------------- checks

def _state(states: tuple[str, ...], pin: str | None) -> dict:
    en, hi = ", ".join(states), ", ".join(STATES_HI[s] for s in states)
    if len(states) > 3:
        en, hi = "the North East", "पूर्वोत्तर राज्यों"
    here = states_of(pin)
    if not here:
        return _check("state", "unknown", f"Only for {en}: we need the PIN code", f"सिर्फ़ {hi} के लिए: पिन कोड चाहिए", "pin")
    if not set(here) & set(states):
        return _check("state", "fail", f"Only for {en}", f"सिर्फ़ {hi} के लिए")
    if set(here) <= set(states):
        return _check("state", "pass", f"The PIN code is in {en}", f"पिन कोड {hi} का है")
    return _check("state", "unknown", f"Only for people who live in {en}", f"सिर्फ़ {hi} में रहने वालों के लिए")


def _age(r: Rule, p: Profile, today: date) -> dict:
    if p.dob is None:
        return _check("age", "unknown", "Date of birth is needed", "जन्म तिथि चाहिए", "dob")
    years = age_on(p.dob, today)
    low, high = r.age or 0, r.max_age
    if isinstance(low, tuple):
        women, men = low
        if p.gender is None and min(low) <= years < max(low):
            return _check("age", "unknown", f"The age limit is {women} for women and {men} for men",
                          f"उम्र की सीमा महिलाओं के लिए {women} और पुरुषों के लिए {men} है", "gender")
        low = {"female": women, "male": men}.get(p.gender, min(low))
    limit = (f"{low} to {high}", f"{low} से {high}") if low and high else (
        (f"{low} or above", f"{low} या उससे ज़्यादा") if low else (f"up to {high}", f"{high} तक"))
    ok = low <= years and (high is None or years <= high)
    return _check("age", "pass" if ok else "fail", f"Age is {years} ({limit[0]})" if ok else f"Age is {years}. The limit is {limit[0]}",
                  f"उम्र {years} साल है ({limit[1]})" if ok else f"उम्र {years} साल है। सीमा {limit[1]} है")


def _income(r: Rule, p: Profile) -> dict:
    lim = format_inr(r.income)
    if p.income is None:
        return _check("income", "unknown", "We need the yearly family income", "परिवार की सालाना आय चाहिए", "income")
    inc = format_inr(p.income)
    if p.income < r.income or (p.income == r.income and not r.under):
        return _check("income", "pass", f"Family income Rs {inc} is within the Rs {lim} limit",
                      f"परिवार की आय {inc} रुपये, {lim} रुपये की सीमा के अंदर है")
    if r.own:        # a family can earn more than the person does
        return _check("income", "unknown", f"The person's own income must be within Rs {lim} a year",
                      f"व्यक्ति की अपनी आय साल में {lim} रुपये की सीमा के अंदर होनी चाहिए")
    return _check("income", "fail", f"Family income Rs {inc} is over the Rs {lim} limit",
                  f"परिवार की आय {inc} रुपये, {lim} रुपये की सीमा से ज़्यादा है")


def _bpl(p: Profile) -> dict:
    if p.bpl == "yes":
        return _check("bpl", "pass", "The family is below the poverty line (BPL)", "परिवार गरीबी रेखा से नीचे (BPL) है")
    if p.bpl == "no":
        return _check("bpl", "fail", "Only for families below the poverty line (BPL)", "सिर्फ़ गरीबी रेखा से नीचे (BPL) वाले परिवारों के लिए")
    return _check("bpl", "unknown", "Check if the family has a BPL card", "देखें कि परिवार के पास BPL कार्ड है या नहीं", "bpl")


def _bpl_or_income(r: Rule, p: Profile) -> dict:
    bpl, income = _bpl(p), _income(r, p)
    for want in ("pass", "unknown"):
        for c in (bpl, income):
            if c["status"] == want:
                return c
    return income


def _level(level: str, p: Profile, today: date) -> dict:
    age = age_on(p.dob, today) if p.dob else None
    if p.is_student == "yes":
        if level == "school":
            return _check("student", "fail", "Only for school students", "सिर्फ़ स्कूल के विद्यार्थियों के लिए")
        return _check("student", "pass", "Studying in college", "कॉलेज में पढ़ाई")
    if p.is_student is None and level != "school":
        return _check("student", "unknown", "We need to know if you are a student", "हमें जानना है कि आप पढ़ाई कर रहे हैं या नहीं", "is_student")
    if level == "college":
        return _check("student", "fail", "Only for college students", "सिर्फ़ कॉलेज के विद्यार्थियों के लिए")
    if age is not None and age <= (SCHOOL_MAX_AGE if level == "school" else STUDENT_MAX_AGE):
        return _check("student", "unknown", "Only for school students", "सिर्फ़ स्कूल के विद्यार्थियों के लिए")
    return _check("student", "fail", "Only for school students", "सिर्फ़ स्कूल के विद्यार्थियों के लिए")


def _checks(r: Rule, s: BrowseScheme, p: Profile, pin: str | None, today: date) -> list[dict]:
    asks_student = p.is_student == "yes"       # category and disability are asked only then
    out = []
    if states := (r.states or ((s.state,) if s.state else ())):
        out.append(_state(states, pin))
    if r.level:
        out.append(_level(r.level, p, today))
    if r.age or r.max_age:
        out.append(_age(r, p, today))
    if r.gender:
        word = ("women and girls", "महिलाओं और लड़कियों")
        status = "unknown" if p.gender is None else "pass" if p.gender == r.gender else "fail"
        out.append(_check("gender", status, f"For {word[0]}", f"{word[1]} के लिए", "gender" if p.gender is None else None))
    if r.cat:
        en, hi = (", ".join(CATEGORY[c][i] for c in r.cat) for i in (0, 1))
        status = "unknown" if p.category is None else "pass" if p.category in r.cat else "fail"
        out.append(_check("category", status, f"For these categories: {en}", f"इन वर्गों के लिए: {hi}",
                          "category" if status == "unknown" and asks_student else None))
    if r.disability:
        status = {"yes": "pass", "no": "fail"}.get(p.disability, "unknown")
        out.append(_check("disability", status, "For people with a disability of 40% or more", "40% या ज़्यादा दिव्यांगता वालों के लिए",
                          "disability" if status == "unknown" and asks_student else None))
    if r.bpl_or_income:
        out.append(_bpl_or_income(r, p))
    else:
        if r.bpl:
            out.append(_bpl(p))
        if r.income:
            out.append(_income(r, p))
    if r.minority:
        out.append(_check("minority", "unknown", "Only for minority communities", "सिर्फ़ अल्पसंख्यक समुदायों के लिए"))
    return out


def match_more(schemes: list[BrowseScheme], profile: dict, today: date) -> dict:
    """The extra schemes that no rule excludes. "needs_pin" counts those we cannot place without a PIN code."""
    p = Profile.model_validate(profile or {})
    pin = str((profile or {}).get("pin") or "")
    results, checked, needs_pin = [], 0, 0
    for s in schemes:
        r = RULES.get(s.id)
        if r is None:
            continue
        checked += 1
        checks = _checks(r, s, p, pin, today)
        if any(c["status"] == "fail" for c in checks):
            continue
        if any(c.get("needs") == "pin" for c in checks):
            needs_pin += 1
            continue
        hindi = (s.hi or s.en).rules
        ask = [{"en": s.en.rules[i], "hi": hindi[i]} for i in r.ask]
        unknown = sum(c["status"] == "unknown" for c in checks)
        # Points we could not check, or left out of our copy, mean we cannot say more than "may match".
        sure = not (unknown or ask or s.more)
        results.append({**s.short_view(), "status": "may_be_eligible" if sure else "may_match", "special": r.special,
                        "checks": checks, "ask": ask, "more": s.more,
                        "missing": [c["needs"] for c in checks if c["status"] == "unknown" and "needs" in c]})
    # Those with the least left to find out come first, and a person's own state before all of India.
    results.sort(key=lambda m: (m["special"], m["status"] != "may_be_eligible",
                                sum(c["status"] == "unknown" for c in m["checks"]), m["state"] is None, len(m["ask"])))
    return {"results": results, "checked": checked, "needs_pin": needs_pin}
