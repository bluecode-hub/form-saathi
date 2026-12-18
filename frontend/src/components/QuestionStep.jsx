import { useState } from "react";
import { parseAnswer } from "../api.js";
import { pick, t } from "../i18n.js";
import { editableText } from "../profile.js";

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
          {errorText}
        </p>
      )}

      {pending ? (
        <div className="panel confirm" aria-live="polite">
          <h2>{s.isThisRight}</h2>
          {pending.original ? (
            <>
              <p>
                {s.youWrote} <strong lang="hi">{pending.original}</strong>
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
              <p>{s.weUnderstood}</p>
              <p className="readback">{pick(pending.readback, lang)}</p>
            </>
          )}
          <div className="button-stack">
            <button type="button" className="btn btn-primary" onClick={confirm} disabled={busy}>
              {busy ? s.checking : s.yesSave}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => {
                setPending(null);
                setError(null);
              }}
            >
              {s.noChange}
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
            autoFocus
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
