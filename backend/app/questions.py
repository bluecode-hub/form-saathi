"""The questions Form Saathi asks.

PROFILE_QUESTIONS are asked once and reused for every scheme.
SCHEME_QUESTIONS belong to one scheme only (asked in milestone 3).
"""

YES_NO = [
    {"value": "yes", "label": {"en": "Yes", "hi": "हाँ"}},
    {"value": "no", "label": {"en": "No", "hi": "नहीं"}},
]
YES_NO_NOT_SURE = YES_NO + [{"value": "not_sure", "label": {"en": "Not sure", "hi": "पता नहीं"}}]

STUDENT_ONLY = {"is_student": "yes"}

# The academic year people are applying for now: 2026-27. Change it each year.
SESSION_YEAR = 2026
OLDEST_PASS_YEAR = SESSION_YEAR - 3    # this choice means "this year or earlier"

PROFILE_QUESTIONS = [
    {
        "id": "name", "type": "name",
        "short": {"en": "Name", "hi": "नाम"},
        "label": {"en": "What is your full name?", "hi": "आपका पूरा नाम क्या है?"},
        "hint": {"en": "As it is written on the documents. Example: Sunita Kumari",
                 "hi": "जैसा दस्तावेज़ों पर लिखा है। जैसे: सुनीता कुमारी"},
    },
    {
        "id": "guardian_name", "type": "name",
        "short": {"en": "Father's or guardian's name", "hi": "पिता या अभिभावक का नाम"},
        "label": {"en": "What is your father's or guardian's name?",
                  "hi": "आपके पिता या अभिभावक का नाम क्या है?"},
        "hint": {"en": "Example: Ramesh Kumar", "hi": "जैसे: रमेश कुमार"},
    },
    {
        "id": "dob", "type": "date",
        "short": {"en": "Date of birth", "hi": "जन्म तिथि"},
        "label": {"en": "What is your date of birth?", "hi": "आपकी जन्म तिथि क्या है?"},
        "hint": {"en": "Day/month/year. Example: 15/08/2005",
                 "hi": "दिन/महीना/साल। जैसे: 15/08/2005 या 15 अगस्त 2005"},
    },
    {
        "id": "gender", "type": "gender",
        "short": {"en": "Gender", "hi": "लिंग"},
        "label": {"en": "What is your gender?", "hi": "आपका लिंग क्या है?"},
        "options": [
            {"value": "female", "label": {"en": "Female (woman or girl)", "hi": "महिला / लड़की"}},
            {"value": "male", "label": {"en": "Male (man or boy)", "hi": "पुरुष / लड़का"}},
            {"value": "other", "label": {"en": "Other", "hi": "अन्य"}},
        ],
    },
    {
        "id": "mobile", "type": "phone",
        "short": {"en": "Mobile number", "hi": "मोबाइल नंबर"},
        "label": {"en": "What is your mobile number?", "hi": "आपका मोबाइल नंबर क्या है?"},
        "hint": {"en": "10 digits. It is used only to fill the forms.",
                 "hi": "10 अंक। यह सिर्फ़ फ़ॉर्म भरने के काम आएगा।"},
    },
    {
        "id": "address", "type": "text",
        "short": {"en": "Address", "hi": "पता"},
        "label": {"en": "What is your address?", "hi": "आपका पता क्या है?"},
        "hint": {"en": "House, street, village or town, district, state",
                 "hi": "मकान, गली, गाँव या शहर, ज़िला, राज्य"},
    },
    {
        "id": "pin", "type": "pin",
        "short": {"en": "PIN code", "hi": "पिन कोड"},
        "label": {"en": "What is your PIN code?", "hi": "आपका पिन कोड क्या है?"},
        "hint": {"en": "6 digits. Example: 110001", "hi": "6 अंक। जैसे: 110001"},
    },
    {
        "id": "income", "type": "amount",
        "short": {"en": "Yearly family income", "hi": "परिवार की सालाना आय"},
        "label": {"en": "What is your family's total income in a year?",
                  "hi": "आपके परिवार की कुल सालाना आय कितनी है?"},
        "hint": {"en": "Add up everyone in the family. Example: 2.5 lakh or 250000",
                 "hi": "परिवार के सभी लोगों की आय जोड़ें। जैसे: ढाई लाख या 250000"},
    },
    {
        "id": "bpl", "type": "yesno3",
        "short": {"en": "Below poverty line (BPL)", "hi": "गरीबी रेखा से नीचे (BPL)"},
        "label": {"en": "Is your family below the poverty line (BPL)?",
                  "hi": "क्या आपका परिवार गरीबी रेखा से नीचे (BPL) है?"},
        "hint": {"en": "For example, if the family has a BPL ration card.",
                 "hi": "जैसे, अगर परिवार के पास BPL राशन कार्ड है।"},
        "options": YES_NO_NOT_SURE,
    },
    {
        "id": "is_student", "type": "yesno",
        "short": {"en": "Studying in college", "hi": "कॉलेज में पढ़ाई"},
        "label": {"en": "Are you studying in a college or university now?",
                  "hi": "क्या आप अभी कॉलेज या विश्वविद्यालय में पढ़ रहे हैं?"},
        "options": YES_NO,
    },
    {
        "id": "college", "type": "text", "show_if": STUDENT_ONLY,
        "short": {"en": "College", "hi": "कॉलेज"},
        "label": {"en": "What is the name of your college?", "hi": "आपके कॉलेज का नाम क्या है?"},
    },
    {
        "id": "course", "type": "text", "show_if": STUDENT_ONLY,
        "short": {"en": "Course", "hi": "कोर्स"},
        "label": {"en": "Which course are you studying?", "hi": "आप कौन-सा कोर्स कर रहे हैं?"},
        "hint": {"en": "Example: B.Tech Computer Science, B.A.", "hi": "जैसे: B.Tech कंप्यूटर साइंस, B.A."},
    },
    {
        "id": "year", "type": "year", "show_if": STUDENT_ONLY,
        "short": {"en": "Year of course", "hi": "कोर्स का साल"},
        "label": {"en": "Which year of the course are you in?", "hi": "आप कोर्स के किस साल में हैं?"},
        "options": [
            {"value": i, "label": {"en": f"Year {i}", "hi": f"{i} साल"}} for i in range(1, 6)
        ],
    },
    {
        "id": "class12_year", "type": "pass_year", "show_if": STUDENT_ONLY,
        "short": {"en": "Year of passing Class 12", "hi": "कक्षा 12 पास करने का साल"},
        "label": {"en": "Which year did you pass Class 12?", "hi": "आपने कक्षा 12 किस साल पास की?"},
        "hint": {"en": "If you joined the second year after a diploma, choose the year you finished the diploma.",
                 "hi": "अगर डिप्लोमा के बाद सीधे दूसरे साल में दाख़िला लिया, तो डिप्लोमा पूरा करने का साल चुनें।"},
        "options": [
            {"value": y, "label": {"en": str(y), "hi": str(y)}} for y in range(SESSION_YEAR, OLDEST_PASS_YEAR, -1)
        ] + [{"value": OLDEST_PASS_YEAR, "label": {"en": f"{OLDEST_PASS_YEAR} or earlier",
                                                   "hi": f"{OLDEST_PASS_YEAR} या उससे पहले"}}],
    },
    {
        "id": "category", "type": "category", "show_if": STUDENT_ONLY,
        "short": {"en": "Category", "hi": "वर्ग"},
        "label": {"en": "Which category are you in?", "hi": "आप किस वर्ग से हैं?"},
        "hint": {"en": "Some scholarships are only for these categories. You can skip this.",
                 "hi": "कुछ छात्रवृत्तियाँ सिर्फ़ इन वर्गों के लिए हैं। आप इसे छोड़ सकते हैं।"},
        "options": [
            {"value": "sc", "label": {"en": "SC (Scheduled Caste)", "hi": "SC (अनुसूचित जाति)"}},
            {"value": "st", "label": {"en": "ST (Scheduled Tribe)", "hi": "ST (अनुसूचित जनजाति)"}},
            {"value": "obc", "label": {"en": "OBC (Other Backward Class)", "hi": "OBC (अन्य पिछड़ा वर्ग)"}},
            {"value": "ebc", "label": {"en": "EBC (Economically Backward Class)", "hi": "EBC (आर्थिक रूप से पिछड़ा वर्ग)"}},
            {"value": "dnt", "label": {"en": "DNT (Denotified or Nomadic Tribe)", "hi": "DNT (विमुक्त या घुमंतू जनजाति)"}},
            {"value": "general", "label": {"en": "General", "hi": "सामान्य"}},
        ],
    },
    {
        "id": "disability", "type": "yesno3", "show_if": STUDENT_ONLY,
        "short": {"en": "Disability of 40% or more", "hi": "40% या ज़्यादा दिव्यांगता"},
        "label": {"en": "Do you have a disability of 40% or more?",
                  "hi": "क्या आपको 40% या उससे ज़्यादा दिव्यांगता है?"},
        "hint": {"en": "As written on a disability certificate. You can skip this.",
                 "hi": "जैसा दिव्यांगता प्रमाण पत्र पर लिखा है। आप इसे छोड़ सकते हैं।"},
        "options": YES_NO_NOT_SURE,
    },
]

# The same question id always means the same question, so an answer given for one
# scheme is used for the others too.
AICTE_APPROVED = {
    "id": "aicte_approved", "type": "yesno3", "options": YES_NO_NOT_SURE,
    "short": {"en": "College approved by AICTE", "hi": "कॉलेज AICTE से मान्यता प्राप्त"},
    "label": {"en": "Is your college approved by AICTE?",
              "hi": "क्या आपका कॉलेज AICTE से मान्यता प्राप्त है?"},
}
LATERAL_ENTRY = {
    "id": "lateral_entry", "type": "yesno3", "options": YES_NO_NOT_SURE,
    "short": {"en": "Lateral entry to second year", "hi": "दूसरे साल में लेटरल एंट्री"},
    "show_if": {"year": 2},
    "label": {"en": "Did you join the second year directly (lateral entry)?",
              "hi": "क्या आपने सीधे दूसरे साल में दाख़िला लिया (लेटरल एंट्री)?"},
}
OTHER_SCHOLARSHIP = {
    "id": "other_scholarship", "type": "yesno3", "options": YES_NO_NOT_SURE,
    "short": {"en": "Other scholarship or fee waiver", "hi": "दूसरी छात्रवृत्ति या फ़ीस माफ़ी"},
    "label": {"en": "Do you get any other scholarship or fee waiver?",
              "hi": "क्या आपको कोई दूसरी छात्रवृत्ति या फ़ीस माफ़ी मिल रही है?"},
}

SCHEME_QUESTIONS = {
    "csss": [
        {
            "id": "above_80_percentile", "type": "yesno3", "options": YES_NO_NOT_SURE,
            "short": {"en": "Above 80th percentile in Class 12", "hi": "कक्षा 12 में 80वें पर्सेंटाइल से ऊपर"},
            "label": {"en": "In Class 12, were you above the 80th percentile of your stream in your board?",
                      "hi": "क्या कक्षा 12 में आप अपने बोर्ड में अपनी स्ट्रीम के 80वें पर्सेंटाइल से ऊपर थे?"},
            "hint": {"en": "This is not the same as 80% marks. Your board publishes the cut-off marks.",
                     "hi": "यह 80% अंक जैसा नहीं है। आपका बोर्ड इसके कट-ऑफ़ अंक बताता है।"},
        },
        {
            "id": "regular_degree", "type": "yesno3", "options": YES_NO_NOT_SURE,
            "short": {"en": "Regular degree course", "hi": "रेगुलर डिग्री कोर्स"},
            "label": {"en": "Is your course a regular degree course (not distance or correspondence)?",
                      "hi": "क्या आपका कोर्स रेगुलर डिग्री कोर्स है (दूरस्थ या पत्राचार नहीं)?"},
        },
        OTHER_SCHOLARSHIP,
    ],
    "pragati": [
        AICTE_APPROVED,
        LATERAL_ENTRY,
        {
            "id": "girls_in_family", "type": "count",
            "short": {"en": "Girls in the family getting it", "hi": "परिवार में यह पाने वाली लड़कियाँ"},
            "label": {"en": "Counting you, how many girls in your family are getting this scholarship?",
                      "hi": "आपको मिलाकर, आपके परिवार की कितनी लड़कियों को यह छात्रवृत्ति मिल रही है?"},
            "hint": {"en": "Example: 1", "hi": "जैसे: 1"},
        },
    ],
    "ignoaps": [],
    "pms-sc": [],
    "pms-st": [],
    "pms-obc": [],
    "saksham": [AICTE_APPROVED, LATERAL_ENTRY],
    "swanath": [
        {
            "id": "parent_loss", "type": "yesno3", "options": YES_NO_NOT_SURE,
            "short": {"en": "Orphan, parent lost to Covid-19, or a martyr's child",
                      "hi": "अनाथ, कोविड-19 में माता-पिता खोए, या शहीद की संतान"},
            "label": {"en": "Is any one of these true for you?", "hi": "क्या इनमें से कोई एक बात आपके लिए सही है?"},
            "hint": {"en": "You are an orphan, or you lost a parent to Covid-19, or your parent in the armed or central forces was martyred.",
                     "hi": "आप अनाथ हैं, या कोविड-19 में माता या पिता को खोया है, या सेना या केंद्रीय बल में आपके माता या पिता शहीद हुए हैं।"},
        },
        AICTE_APPROVED, OTHER_SCHOLARSHIP,
    ],
}

# The same questions when someone answers for their parent. A parent is not asked
# the student questions.
PARENT_LABELS = {
    "name": ("What is their full name?", "उनका पूरा नाम क्या है?"),
    "guardian_name": ("What is their father's, husband's or guardian's name?", "उनके पिता, पति या अभिभावक का नाम क्या है?"),
    "dob": ("What is their date of birth?", "उनकी जन्म तिथि क्या है?"),
    "gender": ("What is their gender?", "उनका लिंग क्या है?"),
    "mobile": ("What is their mobile number?", "उनका मोबाइल नंबर क्या है?"),
    "address": ("What is their address?", "उनका पता क्या है?"),
    "pin": ("What is their PIN code?", "उनका पिन कोड क्या है?"),
    "income": ("What is their family's total income in a year?", "उनके परिवार की कुल सालाना आय कितनी है?"),
    "bpl": ("Is their family below the poverty line (BPL)?", "क्या उनका परिवार गरीबी रेखा से नीचे (BPL) है?"),
}
for _q in PROFILE_QUESTIONS:
    if _q["id"] in PARENT_LABELS:
        _q["label_parent"] = dict(zip(("en", "hi"), PARENT_LABELS[_q["id"]]))

PROFILE_BY_ID = {q["id"]: q for q in PROFILE_QUESTIONS}


def find_question(question_id: str) -> dict | None:
    """'income' for a profile question, 'csss.regular_degree' for a scheme one."""
    if "." in question_id:
        scheme_id, qid = question_id.split(".", 1)
        return next((q for q in SCHEME_QUESTIONS.get(scheme_id, []) if q["id"] == qid), None)
    return PROFILE_BY_ID.get(question_id)
