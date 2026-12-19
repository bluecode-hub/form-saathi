import { useRef, useState } from "react";
import { askScheme, sayPhrase } from "../api.js";
import { t } from "../i18n.js";
import useQuestions from "../useQuestions.js";
import useVoice from "../voice.js";
import VoiceBar from "./VoiceBar.jsx";
import Icon from "./Icon.jsx";

/**
 * "Ask about this scheme". The answer comes only from the scheme's saved details,
 * and the lines it came from are shown below it. Hidden if there is no AI model.
 */
export default function AskScheme({ lang, schemeId, example, children }) {
  const s = t(lang);
  const { questions } = useQuestions();
  const [open, setOpen] = useState(false);
  if (!questions?.ask?.available) return null;
  if (!open) {
    return (
      <button type="button" className="btn btn-outline btn-wide ask-open" onClick={() => setOpen(true)}>
        <Icon name="help" />&nbsp;
        {s.askOpen}
      </button>
    );
  }
  return (
    <AskBox key={lang} lang={lang} schemeId={schemeId} example={example || s.askExample} maxChars={questions.ask.max_chars}>
      {children}
    </AskBox>
  );
}

/** children: where to look when someone asks if they are eligible. */
function AskBox({ lang, schemeId, example, maxChars, children }) {
  const s = t(lang);
  const [text, setText] = useState("");
  const [asked, setAsked] = useState("");
  const [busy, setBusy] = useState(false);
  const [reply, setReply] = useState(null);
  const [problem, setProblem] = useState(null); // a key in i18n.js
  const latest = useRef(0);

  const voice = useVoice({
    id: `ask-${schemeId}`,
    load: () => sayPhrase("ask", lang),
    text: s.askTitle,
    type: "text",
    lang,
    onHeard: (words) => {
      setText(words.slice(0, maxChars));
      ask(words.slice(0, maxChars), true);
    },
  });

  async function ask(question, spoken = false) {
    if (!question.trim()) return;
    if (!spoken) voice.stopAll();
    const mine = (latest.current += 1);
    setBusy(true);
    setProblem(null);
    setReply(null);
    try {
      const r = await askScheme(schemeId, question, lang, spoken);
      if (mine !== latest.current) return;
      setAsked(question);
      setReply(r);
      if (r.speech) voice.play(r.speech);
    } catch (e) {
      if (mine === latest.current) setProblem(e.network ? "networkError" : "askUnavailable");
    } finally {
      if (mine === latest.current) setBusy(false);
    }
  }

  return (
    <section className="panel ask" aria-label={s.askTitle}>
      <h2>{s.askTitle}</h2>
      <p className="hint">{example}</p>
      <VoiceBar voice={voice} lang={lang} busy={busy} speakLabel={s.askSpeak} compact />
      <form
        className="answer-form"
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy) ask(text);
        }}
      >
        <label className="sr-only" htmlFor="ask">{s.askTitle}</label>
        <input
          id="ask"
          className="text-input"
          value={text}
          maxLength={maxChars}
          placeholder={s.askType}
          autoComplete="off"
          onChange={(e) => setText(e.target.value)}
        />
        <button type="submit" className="btn btn-primary" disabled={busy || !text.trim()}>
          {busy ? s.askBusy : s.askButton}
        </button>
      </form>

      <div aria-live="polite">
        {problem && (
          <p className="error-inline">
            <span aria-hidden="true">⚠ </span>
            {s[problem]}
          </p>
        )}
        {reply && (
          <div className="ask-reply">
            <p className="hint">“{asked}”</p>
            {reply.kind === "answer" && (
              <>
                <p className="ask-answer">{reply.answer}</p>
                <p className="ask-from">{s.askFrom}</p>
                <ul className="rule-list">
                  {reply.lines.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              </>
            )}
            {reply.kind === "not_here" && <p className="ask-answer">{s.askNotHere}</p>}
            {reply.kind === "about_me" && (
              <>
                <p className="ask-answer">{s.askAboutMe}</p>
                {children}
              </>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
