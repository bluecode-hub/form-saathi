"""Form Saathi API.

Run locally from the backend folder:
    uvicorn app.main:app --reload

Answers are sent in the body of POST requests, never in the address,
and are never written to logs. The backend does not store the profile:
it lives only on the person's own device.
"""

import base64
from datetime import date, datetime, timedelta, timezone

from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field, ValidationError

from . import about, ask, browse, eligibility
from . import forms
from . import more_rules
from . import papers as paper_check
from . import speech
from .config import get_settings
from .documents import (
    ReaderUnavailable, SampleDocumentReader, UnreadablePhoto, check_document, make_photo_reader,
)
from .parsing import parse_answer
from .pdf import render_answer_sheet
from .questions import PROFILE_QUESTIONS, SCHEME_QUESTIONS, find_question
from .schemes import make_scheme_store
from .uploads import MAX_UPLOAD_BYTES, BadPhoto, is_upload_id, make_upload_store
from .validation import ENGLISH_ONLY_ERROR, needs_english

IST = timezone(timedelta(hours=5, minutes=30))

settings = get_settings()
store = make_scheme_store(settings)
browse_store = browse.make_browse_store(settings, store)
form_store = forms.make_form_store(settings)
document_reader = SampleDocumentReader()
upload_store = make_upload_store(settings)
photo_reader = make_photo_reader(settings)
speaker = speech.make_speaker(settings)
about_agent = about.make_about_agent(settings)
ask_agent = ask.make_ask_agent(settings)

app = FastAPI(title="Form Saathi API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["*"],
)


def today_in_india() -> date:
    return datetime.now(IST).date()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "mode": settings.app_mode}


@app.get("/api/schemes")
def list_schemes() -> dict:
    return {"schemes": [s.summary_view() for s in store.list()]}


@app.get("/api/schemes/{scheme_id}")
def get_scheme(scheme_id: str) -> dict:
    scheme = store.get(scheme_id)
    if scheme is None:
        raise HTTPException(status_code=404, detail="scheme_not_found")
    return scheme.model_dump(mode="json")


@app.get("/api/browse")
def list_browse() -> dict:
    """More schemes. They have no form."""
    return {"schemes": [s.short_view() for s in browse_store.list()]}


@app.get("/api/browse/{scheme_id}")
def get_browse(scheme_id: str) -> dict:
    scheme = browse_store.get(scheme_id)
    if scheme is None:
        raise HTTPException(status_code=404, detail="scheme_not_found")
    return scheme.full_view()


@app.get("/api/questions")
def get_questions() -> dict:
    return {
        "profile": PROFILE_QUESTIONS, "schemes": SCHEME_QUESTIONS,
        # The "tell me about yourself" box. Hidden if no AI model is set up.
        "about": {"available": about_agent is not None,
                  "samples_only": about_agent is not None and about_agent.samples_only,
                  "max_chars": about.MAX_CHARS},
        "ask": {"available": ask_agent is not None, "max_chars": ask.MAX_CHARS},
    }


class AboutRequest(BaseModel):
    text: str = Field(min_length=1, max_length=about.MAX_CHARS)
    profile: dict = {}


@app.post("/api/about")
def about_me(req: AboutRequest) -> dict:
    """Details found in someone's own words. Nothing is saved: the person checks each one."""
    if about_agent is None:
        raise HTTPException(status_code=503, detail="reader_unavailable")
    today = today_in_india()
    try:
        found = about_agent.find(req.text, today)
    except about.AboutUnavailable:
        raise HTTPException(status_code=503, detail="reader_unavailable") from None
    fields = check_document({k: f["value"] for k, f in found.items()}, req.profile, today)
    for f in fields:
        f["words"], f["original"] = found[f["field"]]["words"], found[f["field"]]["original"]
    return {"fields": fields}


class AskRequest(BaseModel):
    scheme_id: str = Field(max_length=100)
    question: str = Field(min_length=1, max_length=ask.MAX_CHARS)
    lang: Literal["en", "hi"]
    aloud: bool = False


@app.post("/api/ask")
def ask_about_scheme(req: AskRequest) -> dict:
    """Answers from one scheme's saved details only. Nothing is saved."""
    if scheme := store.get(req.scheme_id):
        lines = ask.main_lines(scheme, req.lang)
    elif scheme := browse_store.get(req.scheme_id):
        lines = ask.browse_lines(scheme, req.lang)
    else:
        raise HTTPException(status_code=404, detail="scheme_not_found")
    if ask_agent is None:
        raise HTTPException(status_code=503, detail="reader_unavailable")
    try:
        reply = ask_agent.answer(req.question, lines, req.lang)
    except ask.AskUnavailable:
        raise HTTPException(status_code=503, detail="reader_unavailable") from None
    if req.aloud:
        text = reply.get("answer") or speech.PHRASES[f"ask_{reply['kind']}"][req.lang]
        reply["speech"] = _speech(text, req.lang, keep=False)
    return reply


class ParseRequest(BaseModel):
    question_id: str = Field(max_length=60)
    text: str = Field(max_length=500)
    english_only: bool = False


@app.post("/api/parse")
def parse(req: ParseRequest) -> dict:
    question = find_question(req.question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="question_not_found")
    result = parse_answer(question["type"], req.text, today_in_india())
    if req.english_only and result.ok and needs_english(question["type"], result.value):
        return {"ok": False, "error": ENGLISH_ONLY_ERROR}
    return result.to_dict()


# ---------------------------------------------------------------- voice

def _speech(text: str, lang: str, keep: bool) -> dict:
    """The sentence, and its audio if we have a voice. Without audio the browser reads the text."""
    audio = speaker.say(text, lang, keep)
    return {"text": text, "audio": base64.b64encode(audio).decode() if audio else None}


@app.get("/api/speech/questions/{question_id}")
def say_question(question_id: str, lang: Literal["en", "hi"], who: Literal["me", "parent"] = "me") -> dict:
    question = find_question(question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="question_not_found")
    return _speech(speech.question_text(question, lang, who), lang, keep=True)


class SayAnswerItem(BaseModel):
    question_id: str = Field(max_length=60)
    value: str | int


class SayAnswerRequest(SayAnswerItem):
    lang: Literal["en", "hi"]


@app.post("/api/speech/answer")
def say_answer(req: SayAnswerRequest) -> dict:
    """Reads a person's answer back to them. The audio is not kept."""
    question = find_question(req.question_id)
    text = question and speech.answer_text(question, req.value, req.lang, today_in_india())
    if not text:
        raise HTTPException(status_code=404, detail="nothing_to_say")
    return _speech(text, req.lang, keep=False)


class SayAnswersRequest(BaseModel):
    answers: list[SayAnswerItem] = Field(min_length=1, max_length=len(PROFILE_QUESTIONS))
    lang: Literal["en", "hi"]


@app.post("/api/speech/answers")
def say_answers(req: SayAnswersRequest) -> dict:
    """Reads several answers back together. The audio is not kept."""
    pairs = [(find_question(a.question_id), a.value) for a in req.answers]
    text = all(q for q, _ in pairs) and speech.answers_text(pairs, req.lang, today_in_india())
    if not text:
        raise HTTPException(status_code=404, detail="nothing_to_say")
    return _speech(text, req.lang, keep=False)


@app.get("/api/speech/{phrase}")
def say_phrase(phrase: str, lang: Literal["en", "hi"]) -> dict:
    if phrase not in speech.PHRASES:
        raise HTTPException(status_code=404, detail="phrase_not_found")
    return _speech(speech.PHRASES[phrase][lang], lang, keep=True)


class MatchRequest(BaseModel):
    profile: dict = {}
    scheme_answers: dict[str, dict] = {}


@app.post("/api/match")
def match(req: MatchRequest) -> dict:
    ids = [s.id for s in store.list()]
    try:
        today = today_in_india()
        return {**eligibility.match_all(ids, req.profile, req.scheme_answers, today),
                "more": more_rules.match_more(browse_store.list(), req.profile, today)}
    except ValidationError as e:
        fields = [".".join(str(x) for x in err["loc"]) for err in e.errors()]
        raise HTTPException(status_code=422, detail={"invalid_fields": fields}) from None


# ---------------------------------------------------------------- documents

@app.get("/api/documents/samples")
def document_samples() -> dict:
    return {"documents": document_reader.list(), "reads_photos": photo_reader.uses_ai,
            "samples_only": photo_reader.samples_only}


@app.post("/api/uploads")
def upload_link() -> dict:
    """Where to send one photo: our own API when local, S3 on AWS."""
    return upload_store.link()


@app.post("/api/uploads/{upload_id}")
async def upload_photo(upload_id: str, request: Request) -> dict:
    """Local mode only. The photo is the request body. It is kept only until it is read (5 minutes at most)."""
    if not upload_store.direct or not is_upload_id(upload_id):
        raise HTTPException(status_code=404, detail="upload_not_found")
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="photo_too_large")
    if not data:
        raise HTTPException(status_code=400, detail="photo_missing")
    upload_store.put(upload_id, bytes(data))
    return {"ok": True}


class DocumentCheckRequest(BaseModel):
    document_id: str | None = Field(default=None, max_length=60)   # a SAMPLE document
    upload_id: str | None = Field(default=None, max_length=60)     # or an uploaded photo
    profile: dict = {}


@app.post("/api/documents/check")
def document_check(req: DocumentCheckRequest) -> dict:
    today = today_in_india()
    if req.upload_id:
        photo = upload_store.take(req.upload_id)    # deleted here, before it is read
        if photo is None:
            raise HTTPException(status_code=404, detail="upload_not_found")
        try:
            doc = photo_reader.read(photo, today)
        except (BadPhoto, UnreadablePhoto):
            raise HTTPException(status_code=422, detail="unreadable") from None
        except ReaderUnavailable:
            raise HTTPException(status_code=503, detail="reader_unavailable") from None
    else:
        doc = document_reader.read(req.document_id or "")
        if doc is None:
            raise HTTPException(status_code=404, detail="document_not_found")
    fields = check_document(doc["fields"], req.profile, today)
    return {"document": {"id": req.document_id, "kind": doc["kind"], "title": doc["title"]}, "fields": fields,
            "issued_on": doc["issued_on"]}


class Paper(BaseModel):
    kind: str = Field(max_length=40)
    fields: dict[str, str | int] = Field(max_length=20)
    issued_on: str | None = Field(default=None, max_length=20)


class PapersRequest(BaseModel):
    papers: list[Paper] = Field(min_length=1, max_length=paper_check.MAX_PAPERS)
    profile: dict = {}
    scheme_id: str | None = Field(default=None, max_length=40)
    scheme_answers: dict = {}


@app.post("/api/papers/check")
def papers_check(req: PapersRequest) -> dict:
    """Check before you submit: papers that were already read, against each other and the answers. Nothing is saved."""
    scheme = store.get(req.scheme_id) if req.scheme_id else None
    if req.scheme_id and scheme is None:
        raise HTTPException(status_code=404, detail="scheme_not_found")
    try:
        return paper_check.check_papers([p.model_dump() for p in req.papers], req.profile, scheme,
                                        req.scheme_answers, today=today_in_india())
    except ValidationError:
        raise HTTPException(status_code=422, detail="invalid_profile") from None


# ---------------------------------------------------------------- forms

class NewFormRequest(BaseModel):
    scheme_id: str = Field(max_length=40)
    profile: dict[str, dict] = Field(default={}, max_length=60)
    scheme_answers: dict[str, dict] = Field(default={}, max_length=20)


class AnswerRequest(BaseModel):
    field_id: str = Field(max_length=60)
    value: str | int | None


def _load_form(form_id: str) -> dict:
    form = form_store.get(form_id)
    if form is None:
        raise HTTPException(status_code=404, detail="form_not_found")
    return form


@app.post("/api/forms")
def create_form(req: NewFormRequest) -> dict:
    if req.scheme_id not in forms.FORM_FIELDS or store.get(req.scheme_id) is None:
        raise HTTPException(status_code=404, detail="scheme_not_found")
    form = forms.new_form(req.scheme_id, req.profile, req.scheme_answers, today_in_india())
    form_store.save(form)
    return forms.form_view(form, today_in_india())


@app.get("/api/forms/{form_id}")
def get_form(form_id: str) -> dict:
    return forms.form_view(_load_form(form_id), today_in_india())


@app.put("/api/forms/{form_id}/answers")
def answer(form_id: str, req: AnswerRequest) -> dict:
    form = _load_form(form_id)
    error = forms.set_answer(form, req.field_id, req.value, today_in_india())
    if error:
        return {"ok": False, "error": error}
    form_store.save(form)
    return {"ok": True, "form": forms.form_view(form, today_in_india())}


@app.get("/api/forms/{form_id}/pdf")
def answer_sheet(form_id: str) -> Response:
    form = _load_form(form_id)
    today = today_in_india()
    pdf = render_answer_sheet(forms.form_view(form, today), store.get(form["scheme_id"]), today)
    filename = f"form-saathi-{form['scheme_id']}-answer-sheet.pdf"
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"',
                             "Cache-Control": "no-store"})


@app.post("/api/forms/{form_id}/practice")
def practice(form_id: str) -> dict:
    """The practice application. Nothing is sent anywhere."""
    _load_form(form_id)
    return {"demo": True, "reference": forms.demo_reference(),
            "message": {"en": "DEMO. Nothing is sent.", "hi": "डेमो। कुछ भी नहीं भेजा जाता।"}}
