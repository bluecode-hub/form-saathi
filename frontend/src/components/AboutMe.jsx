import { useRef, useState } from "react";
import { sayAnswers, sayPhrase, tellAbout } from "../api.js";
import { pick, t } from "../i18n.js";
import { go } from "../nav.js";
import { displayValue, setField } from "../profile.js";
import useQuestions from "../useQuestions.js";
import useVoice from "../voice.js";
import ConsentStep from "./ConsentStep.jsx";
import LoadError from "./LoadError.jsx";
import VoiceBar, { YesNoStatus } from "./VoiceBar.jsx";

/**
 * "Just tell me about yourself": someone says a few sentences and the agent finds
 * the details. Each one is shown next to their own words. Nothing is saved until
 * they say or tap yes, and a detail that differs from the profile is never replaced
 * without a choice.
 */
export default function AboutMe({ lang, profile, setProfile }) {
  const s = t(lang);
  const { questions, error, retry } = useQuestions();
  if (error) return <LoadError lang={lang} message={s.networkError} onRetry={retry} />;
  if (!questions) return <p className="status">{s.loading}</p>;
  if (profile.consent === null) {
    return <ConsentStep lang={lang} onChoose={(consent) => setProfile((p) => ({ ...p, consent }))} />;
  }
  return <Tell lang={lang} profile={profile} setProfile={setProfile} questions={questions} />;
}

function Tell({ lang, profile, setProfile, questions }) {
  const s = t(lang);
  const { samples_only: samplesOnly, max_chars: maxChars } = questions.about;
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState(null); // a key in i18n.js
  const [found, setFound] = useState(null);
  const [choice, setChoice] = useState({}); // field -> "removed" | "now" | "old"

  const voice = useVoice({
    id: "about",
    load: () => sayPhrase("about", lang),
    text: s.aboutTitle,
    type: "text",
    lang,
    onHeard: (words) => {
      const all = `${text} ${words}`.trim().slice(0, maxChars);
      setText(all);
      find(all, true);
    },
  });

  const byId = Object.fromEntries(questions.profile.map((q) => [q.id, q]));

  async function find(words, spoken = false) {
    if (busy || !words.trim()) return;
    if (!spoken) voice.stopAll();
    setBusy(true);
    setProblem(null);
    try {
      const values = Object.fromEntries(Object.entries(profile.fields).map(([k, v]) => [k, v.value]));
      const { fields } = await tellAbout(words, values);
      if (fields.length === 0) {
        setProblem("aboutNothing");
        if (spoken) voice.askAgain("again", s.aboutNothing);
        return;
      }
      setChoice({});
      setFound(fields);
      const fresh = fields.filter((f) => f.status === "new");
      // Differences need a choice between two values, so they are chosen by tapping.
      if (spoken && fresh.length === fields.length) {
        const answers = fresh.map((f) => ({ question_id: f.field, value: f.document_value }));
        voice.confirm({
          load: () => sayAnswers(answers, lang),
          text: s.aboutFound,
          onYes: () => latest.current.save(),
          onNo: () => {
            latest.current.redo();
            voice.askAgain("retry");
          },
        });
      }
    } catch (e) {
      setProblem(e.network ? "networkError" : "aboutUnavailable");
    } finally {
      setBusy(false);
    }
  }

  function redo() {
    voice.stopAll();
    setFound(null);
    setText("");
  }

  function save() {
    const undecided = found.some((f) => f.status === "different" && !choice[f.field]);
    if (undecided) {
      setProblem("aboutChooseFirst");
      return;
    }
    voice.stopAll();
    const keep = found.filter(
      (f) => (f.status === "new" && choice[f.field] !== "removed") || (f.status === "different" && choice[f.field] === "now")
    );
    setProfile((p) => keep.reduce((acc, f) => setField(acc, f.field, f.document_value, "about", f.original), p));
    go("#/profile"); // asks only what is still missing
  }

  const latest = useRef({});
  latest.current = { save, redo };

  const problemText = problem && (
    <p className="error-inline" role="alert">
      <span aria-hidden="true">⚠ </span>
      {s[problem]}
    </p>
  );

  if (found) {
    const set = (id, v) => {
      voice.stopAll();
      setProblem(null);
      setChoice((c) => ({ ...c, [id]: v }));
    };
    return (
      <section className="step">
        <h1>{found.every((f) => f.status === "same") ? s.aboutNothingNew : s.aboutFound}</h1>
        <YesNoStatus voice={voice} lang={lang} />
        <ul className="doc-list">
          {found.map((f) => {
            const q = byId[f.field];
            const value = displayValue(q, f.document_value, lang);
            const c = choice[f.field];
            return (
              <li key={f.field} className={`panel doc-item doc-${f.status}${c === "removed" ? " is-removed" : ""}`}>
                <h2 className="doc-field">{pick(q.short, lang)}</h2>
                <p className="readback">{value}</p>
                <p className="hint">{s.youSaid(f.words)}</p>
                {f.status === "same" && <p>✓ {s.sameAsYours}</p>}
                {f.status === "new" &&
                  (c === "removed" ? (
                    <>
                      <p role="status">{s.removed}</p>
                      <button type="button" className="btn btn-quiet" onClick={() => set(f.field, null)}>
                        {s.putBack}
                      </button>
                    </>
                  ) : (
                    <button type="button" className="btn btn-quiet" onClick={() => set(f.field, "removed")}>
                      <span aria-hidden="true">✗ </span>
                      {s.remove}
                      <span className="sr-only">: {pick(q.short, lang)}</span>
                    </button>
                  ))}
                {f.status === "different" && (
                  <>
                    <p className="mismatch">
                      <span aria-hidden="true">⚠ </span>
                      {s.aboutDiffers(displayValue(q, f.profile_value, lang), value)}
                    </p>
                    <div className="option-list">
                      {[
                        ["old", s.aboutOld(displayValue(q, f.profile_value, lang))],
                        ["now", s.aboutNow(value)],
                      ].map(([id, label]) => (
                        <button
                          key={id}
                          type="button"
                          className={`btn btn-option${c === id ? " is-chosen" : ""}`}
                          aria-pressed={c === id}
                          onClick={() => set(f.field, id)}
                        >
                          {c === id && <span aria-hidden="true">✓ </span>}
                          {label}
                        </button>
                      ))}
                    </div>
                  </>
                )}
              </li>
            );
          })}
        </ul>
        {problemText}
        <div className="button-stack">
          <button type="button" className="btn btn-primary" onClick={save}>
            {s.aboutSave}
          </button>
          <button type="button" className="btn btn-outline" onClick={redo}>
            {s.aboutRedo}
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="step">
      <h1>{s.aboutTitle}</h1>
      <p className="intro">{s.aboutIntro}</p>
      <p className="hint">{s.aboutExample}</p>
      <p className="panel panel-note">
        {samplesOnly ? (
          <strong>
            <span aria-hidden="true">⚠ </span>
            {s.aboutSamplesOnly}
          </strong>
        ) : (
          s.aboutPrivacy
        )}
      </p>
      {problemText}
      <VoiceBar voice={voice} lang={lang} busy={busy} speakLabel={s.aboutSpeak} />
      <form
        className="answer-form"
        onSubmit={(e) => {
          e.preventDefault();
          find(text);
        }}
      >
        <label className="sr-only" htmlFor="about">
          {s.typeHere}
        </label>
        <textarea
          id="about"
          className="text-input about-text"
          value={text}
          maxLength={maxChars}
          placeholder={s.typeHere}
          onChange={(e) => setText(e.target.value)}
        />
        <button type="submit" className="btn btn-primary" disabled={busy || !text.trim()}>
          {busy ? s.aboutFinding : s.aboutFind}
        </button>
      </form>
      <a className="back-link" href="#/profile">
        {s.oneByOne}
        <span aria-hidden="true"> →</span>
      </a>
    </section>
  );
}
