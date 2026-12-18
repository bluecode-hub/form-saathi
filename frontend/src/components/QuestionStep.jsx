import { useState } from "react";
import { parseAnswer } from "../api.js";
import { pick, t } from "../i18n.js";
import { displayValue, editableText } from "../profile.js";
import useVoice, { stopSpeaking } from "../voice.js";
import VoiceBar from "./VoiceBar.jsx";

const INPUT_PROPS = {
  phone: { type: "tel", inputMode: "numeric", autoComplete: "off" },
  pin: { type: "text", inputMode: "numeric", autoComplete: "off" },
  count: { type: "text", inputMode: "numeric", autoComplete: "off" },
};

const LATIN_ONLY = {
  en: "Please write the name in English letters.",
  hi: "कृपया नाम अंग्रेज़ी अक्षरों में लिखें।",
};

/**
 * One question on one screen. Choice questions are answered by tapping.
 * Typed answers are checked by the backend; amounts, dates and Hindi names
 * are read back before they are saved. Nothing doubtful is saved silently.
 * A spoken answer is always shown, read back and confirmed, whatever its type.
 */
export default function QuestionStep({
  question,
  lang,
  savedValue,
  progress,
  onSave,
  onSkip,
  onBack,
  englishOnly = false,
  note = null,
  backLabel = null,
}) {
  const s = t(lang);
  const [text, setText] = useState(() => editableText(question, savedValue));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null); // {en, hi} from the backend, or "network"
  const [pending, setPending] = useState(null); // a parsed answer waiting for "Is this right?"
  const [spelling, setSpelling] = useState("");

  const [heard, setHeard] = useState(null); // what the microphone understood

  const voice = useVoice({
    questionId: question.id,
    type: question.type,
    label: pick(question.label, lang),
    lang,
    // The official form needs these in English letters, so listen in English.
    listenLang: englishOnly && question.type === "text" ? "en" : lang,
    onHeard: takeSpoken,
  });

  // A spoken answer goes through the same checks as a typed one.
  async function takeSpoken(words) {
    setHeard(words);
    if (!question.options) setText(words); // so it can be corrected by typing
    const r = await check(words);
    if (!r) return;
    if (!r.ok) {
      setError(r.error);
      voice.askAgain(pick(r.error, lang));
      return;
    }
    const readback = r.readback || {
      en: displayValue(question, r.value, "en"),
      hi: displayValue(question, r.value, "hi"),
    };
    setPending({ ...r, readback, spoken: true });
    setSpelling(String(r.value));
    voice.readAnswer(r.value, pick(readback, lang));
  }

  function leavePending() {
    stopSpeaking();
    setPending(null);
    setError(null);
    setHeard(null);
  }

  const errorText = error === "network" ? s.networkError : pick(error, lang);

  async function check(answer) {
    setBusy(true);
    setError(null);
    try {
      return await parseAnswer(question.id, answer, englishOnly);
    } catch {
      setError("network");
      return null;
    } finally {
      setBusy(false);
    }
  }

  // onSave may return a promise with an error {en, hi}, e.g. if the form refused the value.
  async function save(value) {
    setBusy(true);
    try {
      const err = await onSave(value);
      if (err) setError(err);
      return !err;
    } catch {
      setError("network");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    setHeard(null);
    voice.clearProblem();
    const r = await check(text);
    if (!r) return;
    if (!r.ok) setError(r.error);
    else if (r.confirm) {
      setPending(r);
      setSpelling(r.value);
    } else save(r.value);
  }

  async function confirm() {
    // A Hindi name whose English spelling was corrected: check the new spelling too.
    if (pending.original && spelling.trim() !== pending.value) {
      const r = await check(spelling);
      if (!r) return;
      if (!r.ok) setError(r.error);
      else if (r.confirm) setError(LATIN_ONLY);
      else save(r.value);
      return;
    }
    if (!(await save(pending.value))) setPending(null);
  }

  const nav = (
    <div className="step-nav">
      <button type="button" className="btn btn-quiet" onClick={onBack}>
        <span aria-hidden="true">← </span>
        {backLabel || s.backButton}
      </button>
      <button type="button" className="btn btn-quiet" onClick={onSkip}>
        {s.skip}
        <span aria-hidden="true"> →</span>
      </button>
    </div>
  );

  return (
    <section className="step">
      {progress && <p className="progress">{progress}</p>}
      <h1 id={`q-${question.id}`}>{pick(question.label, lang)}</h1>
      {question.hint && <p className="hint">{pick(question.hint, lang)}</p>}
      {note && (
        <p className="panel panel-note">
          <span aria-hidden="true">ⓘ </span>
          {note}
        </p>
      )}

      {error && (
        <p className="error-inline" role="alert">
          <span aria-hidden="true">⚠ </span>
          {heard && !pending && `${s.weHeard} “${heard}”. `}
          {errorText}
        </p>
      )}

      {!pending && <VoiceBar voice={voice} lang={lang} busy={busy} />}

      {pending ? (
        <div className="panel confirm" aria-live="polite">
          <h2>{s.isThisRight}</h2>
          {pending.original ? (
            <>
              <p>
                {pending.spoken ? s.weHeard : s.youWrote} <strong lang="hi">{pending.original}</strong>
              </p>
              <label className="field-label" htmlFor="spelling">
                {s.englishSpelling}
              </label>
              <input
                id="spelling"
                className="text-input"
                lang="en"
                value={spelling}
                onChange={(e) => setSpelling(e.target.value)}
                autoComplete="off"
              />
            </>
          ) : (
            <>
              {pending.spoken && <p>{s.weHeard} “{heard}”</p>}
              <p>{s.weUnderstood}</p>
              <p className="readback">{pick(pending.readback, lang)}</p>
            </>
          )}
          <div className="button-stack">
            <button type="button" className="btn btn-primary" onClick={confirm} disabled={busy}>
              {busy ? s.checking : s.yesSave}
            </button>
            {pending.spoken && (
              <button
                type="button"
                className="btn btn-outline"
                disabled={busy}
                onClick={() => {
                  leavePending();
                  voice.listen();
                }}
              >
                <span aria-hidden="true">🎤&nbsp;</span>
                {s.speakAgain}
              </button>
            )}
            <button type="button" className="btn btn-outline" onClick={leavePending}>
              {pending.spoken ? (question.options ? s.tapInstead : s.typeInstead) : s.noChange}
            </button>
          </div>
        </div>
      ) : question.options ? (
        <div className="option-list" role="group" aria-labelledby={`q-${question.id}`}>
          {question.options.map((opt) => {
            const chosen = savedValue !== undefined && String(savedValue) === String(opt.value);
            return (
              <button
                key={opt.value}
                type="button"
                className={`btn btn-option${chosen ? " is-chosen" : ""}`}
                aria-pressed={chosen}
                disabled={busy}
                onClick={() => save(opt.value)}
              >
                {chosen && <span aria-hidden="true">✓ </span>}
                {pick(opt.label, lang)}
              </button>
            );
          })}
        </div>
      ) : (
        <form onSubmit={submit} className="answer-form">
          <label className="sr-only" htmlFor="answer">
            {s.typeHere}
          </label>
          <input
            id="answer"
            className="text-input"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={s.typeHere}
            autoFocus={!voice.on} // the keyboard would cover the Speak button
            autoComplete="off"
            {...(INPUT_PROPS[question.type] || { type: "text" })}
          />
          <button type="submit" className="btn btn-primary" disabled={busy || !text.trim()}>
            {busy ? s.checking : s.next}
          </button>
        </form>
      )}

      {nav}
    </section>
  );
}
