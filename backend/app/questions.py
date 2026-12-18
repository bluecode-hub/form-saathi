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

PROFILE_QUESTIONS = [
    {
        "id": "name", "type": "name",
        "short": {"en": "Name", "hi": "नाम"},
        "label": {"en": "What is your full name?", "hi": "आपका पूरा नाम क्या है?"},
        "hint": {"en": "As it is written on your documents. Example: Sunita Kumari",
                 "hi": "जैसा आपके दस्तावेज़ों पर लिखा है। जैसे: सुनीता कुमारी"},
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
        "hint": {"en": "10 digits. It is used only to fill your forms.",
                 "hi": "10 अंक। यह सिर्फ़ आपके फ़ॉर्म भरने के काम आएगा।"},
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
        "hint": {"en": "For example, if your family has a BPL ration card.",
                 "hi": "जैसे, अगर आपके परिवार के पास BPL राशन कार्ड है।"},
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
]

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
        {
            "id": "other_scholarship", "type": "yesno3", "options": YES_NO_NOT_SURE,
            "short": {"en": "Other scholarship or fee waiver", "hi": "दूसरी छात्रवृत्ति या फ़ीस माफ़ी"},
            "label": {"en": "Do you get any other scholarship or fee waiver?",
                      "hi": "क्या आपको कोई दूसरी छात्रवृत्ति या फ़ीस माफ़ी मिल रही है?"},
        },
    ],
    "pragati": [
        {
            "id": "aicte_approved", "type": "yesno3", "options": YES_NO_NOT_SURE,
            "short": {"en": "College approved by AICTE", "hi": "कॉलेज AICTE से मान्यता प्राप्त"},
            "label": {"en": "Is your college approved by AICTE?",
                      "hi": "क्या आपका कॉलेज AICTE से मान्यता प्राप्त है?"},
        },
        {
            "id": "lateral_entry", "type": "yesno3", "options": YES_NO_NOT_SURE,
            "short": {"en": "Lateral entry to second year", "hi": "दूसरे साल में लेटरल एंट्री"},
            "show_if": {"year": 2},
            "label": {"en": "Did you join the second year directly (lateral entry)?",
                      "hi": "क्या आपने सीधे दूसरे साल में दाख़िला लिया (लेटरल एंट्री)?"},
        },
        {
            "id": "girls_in_family", "type": "count",
            "short": {"en": "Girls in the family getting it", "hi": "परिवार में यह पाने वाली लड़कियाँ"},
            "label": {"en": "Counting you, how many girls in your family are getting this scholarship?",
                      "hi": "आपको मिलाकर, आपके परिवार की कितनी लड़कियों को यह छात्रवृत्ति मिल रही है?"},
            "hint": {"en": "Example: 1", "hi": "जैसे: 1"},
        },
    ],
    "ignoaps": [],
}

PROFILE_BY_ID = {q["id"]: q for q in PROFILE_QUESTIONS}


def find_question(question_id: str) -> dict | None:
    """'income' for a profile question, 'csss.regular_degree' for a scheme one."""
    if "." in question_id:
        scheme_id, qid = question_id.split(".", 1)
        return next((q for q in SCHEME_QUESTIONS.get(scheme_id, []) if q["id"] == qid), None)
    return PROFILE_BY_ID.get(question_id)
