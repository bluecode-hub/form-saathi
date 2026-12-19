"""The PDF answer sheet: the person copies these answers into the official form.

It is NOT an official form, and it says so on every page. Official
scholarship forms are filled online in English, so the sheet is in English.
"""

from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .forms import field_question
from .parsing import MONTH_NAMES, format_inr
from .schemes import Scheme

NOT_OFFICIAL = "This is NOT an official form."
STATUS_TEXT = {
    "may_be_eligible": "You may be eligible (fixed rules only; the official office decides).",
    "may_match": "May match, a few questions left.",
    "not_eligible": "Does not match these rules.",
}
DOCUMENT_NAMES = {
    "income_certificate": "income certificate",
    "marksheet": "marksheet",
    "bpl_card": "BPL card",
}


# The sheet follows the order of the official application, so each answer can be
# copied straight across. Scholarship steps are from the NSP Student User Manual
# ("Fill Application": General Information, Academic Details, Application Specific,
# Scheme Specific Details, Upload Document(s)). Field names are Form Saathi's own.
NSP_SECTIONS = [
    ("Step 1. One Time Registration (OTR) and General Information",
     ["name", "guardian_name", "dob", "gender", "mobile", "address", "pin", "income", "category", "disability"]),
    ("Step 2. Academic Details: Present Course / Class Details",
     ["is_student", "college", "course", "year", "class12_year"]),
    ("Step 3. Scheme Specific Details", None),  # None: this scheme's own questions
]
NSP_ALSO_NEEDED = [
    "Mother's name and your domicile state",
    "Institute enrolment number, and your institute's AISHE code if you know it",
    "Class 10 and Class 12 roll numbers and percentages, and the marksheets",
    "Competitive exam name, roll number and year, if you have one",
    "Income certificate and other documents your scheme asks for, to upload",
    "Aadhaar and bank details. Form Saathi never asks for these: enter them only on the official portal.",
]
PENSION_SECTIONS = [
    ("Personal details", ["name", "guardian_name", "dob", "gender", "mobile"]),
    ("Address", ["address", "pin"]),
    ("Eligibility", ["bpl"]),
]
PENSION_ALSO_NEEDED = [
    "Proof of age",
    "BPL card or BPL certificate",
    "Recent passport-size photographs",
    "Your state's application form, from the Gram Panchayat, Block or Social Welfare office",
    "Bank or post office account details. Form Saathi never asks for these: give them only at the office.",
]


def sections_for(view: dict) -> list[tuple[str, list[dict]]]:
    """Group the form's fields into the official application's steps, in order."""
    by_id = {f["id"]: f for f in view["fields"]}
    plan = PENSION_SECTIONS if view["scheme_id"] == "ignoaps" else NSP_SECTIONS
    out, used = [], set()
    for title, ids in plan:
        if ids is None:
            ids = [i for i in by_id if "." in i]
        fields = [by_id[i] for i in ids if i in by_id]
        used.update(f["id"] for f in fields)
        if fields:
            out.append((title, fields))
    rest = [f for f in view["fields"] if f["id"] not in used]
    if rest:
        out.append(("Other details", rest))
    return out


def _date_en(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTH_NAMES['en'][d.month - 1]} {d.year}"


def display_en(field: dict) -> str:
    if "value" not in field:
        return "Not answered"
    value = field["value"]
    q = field_question(field["id"])
    if q.get("options"):
        for opt in q["options"]:
            if str(opt["value"]) == str(value):
                return opt["label"]["en"]
    if field["type"] == "amount":
        return f"Rs {format_inr(value)}"
    if field["type"] == "date":
        return _date_en(value)
    return str(value)


def source_en(field: dict) -> str:
    source = field.get("source")
    if source == "profile":
        origin = field.get("origin", "")
        if origin.startswith("document:"):
            kind = origin.split(":", 1)[1]
            return f"Your profile (from your {DOCUMENT_NAMES.get(kind, 'document')})"
        if origin == "about":
            return "Your profile (from what you told us)"
        return "Your profile"
    if source == "earlier":
        return "Answered earlier"
    if source == "form":
        return "Answered for this form"
    return ""


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#444444"))
    canvas.drawString(18 * mm, 10 * mm,
                      f"Form Saathi answer sheet. {NOT_OFFICIAL} Form Saathi is not a government website.")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def render_answer_sheet(view: dict, scheme: Scheme, today: date) -> bytes:
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=11, leading=15)
    small = ParagraphStyle("small", parent=body, fontSize=9.5, leading=12)
    cell = ParagraphStyle("cell", parent=body, fontSize=10.5, leading=13)
    title = ParagraphStyle("title", parent=styles["Title"], fontSize=16, leading=20, spaceAfter=6)
    warn = ParagraphStyle("warn", parent=body, fontSize=12, leading=16, textColor=colors.HexColor("#8a1c1c"))

    def p(text, style=body):
        return Paragraph(escape(text), style)

    story = [
        Paragraph(escape(f"Answer sheet: {scheme.name.en}"), title),
        p(f"{NOT_OFFICIAL} Copy these answers into the official application yourself. "
          "Form Saathi is not a government website. Please confirm every detail on the official page.", warn),
        Spacer(1, 4 * mm),
        p(f"Prepared on {_date_en(today.isoformat())}. "
          + (f"Scheme details checked on {_date_en(scheme.checked_on.isoformat())}." if scheme.checked_on else
             "Scheme details are from a public dataset and may be old. Check the official page.")),
    ]

    result = view["eligibility"]
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("<b>Rule check:</b> " + escape(STATUS_TEXT[result["status"]]), body))
    for c in result["checks"]:
        if c["status"] != "pass":
            mark = "Does not meet" if c["status"] == "fail" else "Not known yet"
            story.append(p(f"- {mark}: {c['text']['en']}", small))

    head = ParagraphStyle("head", parent=body, fontSize=12, leading=15, textColor=colors.white)
    story.append(Spacer(1, 3 * mm))
    for section_title, fields in sections_for(view):
        rows = [[Paragraph("<b>" + escape(section_title) + "</b>", head), "", ""],
                [p("Question", small), p("Your answer", small), p("Where it came from", small)]]
        for f in fields:
            rows.append([p(f["short"]["en"], cell), p(display_en(f), cell), p(source_en(f), small)])
        table = Table(rows, colWidths=[55 * mm, 70 * mm, 49 * mm], repeatRows=2)
        table.setStyle(TableStyle([
            ("SPAN", (0, 0), (-1, 0)),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b5d57")),
            ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#e6efee")),
            ("GRID", (0, 1), (-1, -1), 0.6, colors.HexColor("#999999")),
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#0b5d57")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story += [Spacer(1, 3 * mm), table]

    also = PENSION_ALSO_NEEDED if view["scheme_id"] == "ignoaps" else NSP_ALSO_NEEDED
    story += [Spacer(1, 4 * mm), Paragraph("<b>Keep these ready. Form Saathi does not collect them:</b>", body)]
    story += [p(f"- {item}", small) for item in also]
    story.append(Spacer(1, 3 * mm))

    story.append(p(f"Answered: {view['filled']} of {view['total']}."))
    story.append(p(scheme.how_to_apply.en))
    if scheme.apply_url:
        story.append(p(f"Apply: {scheme.apply_url}"))
    story.append(p(f"Official details: {scheme.details_url}"))
    story.append(p(f"Need help? {scheme.help_text.en}" + (f" {scheme.help_url}" if scheme.help_url else "")))

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm,
                            title=f"Form Saathi answer sheet - {scheme.short_name.en}",
                            author="Form Saathi", subject=NOT_OFFICIAL)
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
