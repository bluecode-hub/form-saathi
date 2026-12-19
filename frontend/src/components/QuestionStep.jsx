import { useEffect, useRef, useState } from "react";
import { parseAnswer, sayAnswer, sayQuestion } from "../api.js";
import { pick, t } from "../i18n.js";
import { displayValue, editableText, isHindi } from "../profile.js";
import useVoice from "../voice.js";
import VoiceBar, { YesNoStatus } from "./VoiceBar.jsx";
import Icon from "./Icon.jsx";

const INPUT_PROPS = {
  phone: { type: "tel", inputMode: "numeric", autoComplete: "off" },
  pin: { type: "text", inputMode: "numeric", autoComplete: "off" },
  count: { type: "text", inputMode: "numeric", autoComplete: "off" },
};

const LATIN_ONLY = {
  en: "Please write this in English letters.",
  hi: "कृपया इसे अंग्रेज़ी अक्षरों में लिखें।",
};

/**
 * One question on one screen. Choice questions are answered by tapping.
 * Typed answers are checked by the backend; amounts, dates and Hindi names
 * are read back before they are saved. Nothing doubtful is saved silently.
 * onSave(value, hindi) also gets the Hindi spelling, if that is what they gave.
 * A spoken answer is always shown, read back and confirmed, whatever its type,
 * by tapping or by saying yes.
 */
export default function QuestionStep({
  question,
  lang,
  savedValue,
  progress,
  part = null, // [this question, of how many], for the bar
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
    id: question.id,
    load: () => sayQuestion(question.id, lang, question.who),
    text: pick(question.label, lang),
    type: question.type,
    lang,
    // The official form needs these in English letters, so listen in English.
    listenLang: englishOnly && question.type === "text" ? "en" : lang,
    onHeard: takeSpoken,
    onSkip,
  });

  // A spoken answer goes through the same checks as a typed one.
  async function takeSpoken(words) {
    setHeard(words);
    if (!question.options) setText(words); // so it can be corrected by typing
    const r = await check(words);
    if (!r) return;
    if (!r.ok) {
      setError(r.error);
      voice.askAgain("again", pick(r.error, lang));
      return;
    }
    const readback = r.readback || {
      en: displayValue(question, r.value, "en"),
      hi: displayValue(question, r.value, "hi"),
    };
    setPending({ ...r, readback, spoken: true });
    setSpelling(String(r.value));
    voice.confirm({
      load: () => sayAnswer(question.id, r.value, lang),
      text: pick(readback, lang),
      onYes: () => latest.current.confirm(),
      onNo: () => {
        latest.current.leavePending();
        voice.askAgain("retry");
      },
    });
  }

  // An answer saved in Hindi opens with its English spelling, ready to check.
  useEffect(() => {
    if (question.options || !isHindi(savedValue) || (lang === "hi" && !englishOnly)) return undefined;
    let left = false;
    parseAnswer(question.id, savedValue, englishOnly)
      .then((r) => {
        if (left || !r.ok || !r.original) return;
        voice.stopAll();
        setPending(r);
        setSpelling(r.value);
      })
      .catch(() => {}); // they can still type it
    return () => {
      left = true;
    };
    // Only when the question opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function leavePending() {
    voice.stopAll();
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
  async function save(value, hindi) {
    setBusy(true);
    try {
      const err = await onSave(value, hindi);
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
    voice.stopAll();
    // A Hindi name whose English spelling was corrected: check the new spelling too.
    if (pending.original && spelling.trim() !== pending.value) {
      const r = await check(spelling);
      if (!r) return;
      if (!r.ok) setError(r.error);
      else if (r.confirm) setError(LATIN_ONLY);
      else save(r.value, pending.original);
      return;
    }
    if (!(await save(pending.value, pending.original))) setPending(null);
  }

  // A spoken "yes" arrives later, so it must use the newest answer and spelling.
  const latest = useRef({});
  latest.current = { confirm, leavePending };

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
      {part && <div className="progress-bar" aria-hidden="true"><span style={{ width: `${(100 * part[0]) / part[1]}%` }} /></div>}
      <h1 id={`q-${question.id}`}>{pick(question.label, lang)}</h1>
      {question.hint && <p className="hint">{pick(question.hint, lang)}</p>}
      {note && !pending && (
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
              <textarea
                id="spelling"
                className="text-input"
                rows={spelling.length > 24 ? 3 : 1} // the whole spelling must be visible
                lang="en"
                value={spelling}
                onFocus={voice.stopAll} // correcting by hand: stop listening for "yes"
                onChange={(e) => setSpelling(e.target.value.replace(/\n/g, " "))}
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
          {pending.spoken && <YesNoStatus voice={voice} lang={lang} />}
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
                <Icon name="mic" />&nbsp;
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
