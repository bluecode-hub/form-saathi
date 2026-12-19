import { useState } from "react";
import { t } from "../i18n.js";
import { go } from "../nav.js";
import { questionsFor, setField, shownName, visibleQuestions } from "../profile.js";
import useQuestions from "../useQuestions.js";
import ConsentStep from "./ConsentStep.jsx";
import LoadError from "./LoadError.jsx";
import QuestionStep from "./QuestionStep.jsx";

/**
 * Builds the profile one question at a time.
 * With editId it asks just that one question, then returns to the profile page.
 */
export default function ProfileWizard({ lang, who, profile, setProfile, editId, skipped, setSkipped }) {
  const s = t(lang);
  const { questions, error, retry } = useQuestions();
  const [currentId, setCurrentId] = useState(null);

  if (error) return <LoadError lang={lang} message={s.networkError} onRetry={retry} />;
  if (!questions) return <p className="status">{s.loading}</p>;

  if (profile.consent === null && !editId) {
    return <ConsentStep lang={lang} who={who} onChoose={(consent) => setProfile((p) => ({ ...p, consent }))} />;
  }

  const all = questionsFor(who, questions.profile);
  const fields = profile.fields;

  // ---- one question only
  if (editId) {
    const q = all.find((x) => x.id === editId);
    if (!q) {
      go("#/profile/review");
      return null;
    }
    return (
      <QuestionStep
        key={q.id}
        question={q}
        lang={lang}
        savedValue={fields[q.id]?.value}
        onSave={(value, hindi) => {
          setProfile((p) => setField(p, q.id, value, "typed", hindi));
          go("#/profile/review");
        }}
        onSkip={() => go("#/profile/review")}
        onBack={() => go("#/profile/review")}
      />
    );
  }

  // ---- the whole profile, in order
  const isOpen = (q, f) => !(q.id in f) && !skipped.has(q.id);
  const visible = visibleQuestions(all, fields);
  const current = visible.find((q) => q.id === currentId) || visible.find((q) => isOpen(q, fields));

  if (!current) {
    return (
      <section className="step">
        <h1>{(who === "parent" ? s.schemesFor : s.hello)(shownName(profile, lang))}</h1>
        <div className="button-stack">
          <a className="btn btn-primary" href="#/matches">{s.seeMatches}</a>
          <a className="btn btn-quiet" href="#/profile/document">{s.checkWithDocument}</a>
          <a className="btn btn-quiet" href="#/profile/review">{s.myProfile}</a>
        </div>
      </section>
    );
  }

  const index = visible.indexOf(current);

  // The next unanswered question, using the newest answers (e.g. student questions
  // appear only after "Yes, I am a student").
  function moveOn(newFields, newSkipped) {
    const list = visibleQuestions(all, newFields);
    const from = list.findIndex((q) => q.id === current.id);
    const next = list.slice(from + 1).find((q) => !(q.id in newFields) && !newSkipped.has(q.id));
    if (next) setCurrentId(next.id);
    else go("#/matches");
  }

  function save(value, hindi) {
    const updated = setField(profile, current.id, value);
    setProfile((p) => setField(p, current.id, value, "typed", hindi));
    moveOn(updated.fields, skipped);
  }

  function skip() {
    const newSkipped = new Set(skipped).add(current.id);
    setSkipped(newSkipped);
    moveOn(fields, newSkipped);
  }

  function back() {
    if (index > 0) setCurrentId(visible[index - 1].id);
    else go("#/");
  }

  return (
    <QuestionStep
      key={current.id}
      question={current}
      lang={lang}
      savedValue={fields[current.id]?.value}
      progress={s.questionOf(index + 1, visible.length)}
      part={[index + 1, visible.length]}
      onSave={save}
      onSkip={skip}
      onBack={back}
    />
  );
}
