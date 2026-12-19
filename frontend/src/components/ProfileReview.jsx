import { useEffect, useState } from "react";
import { parseAnswer } from "../api.js";
import { pick, t } from "../i18n.js";
import { displayValue, hasAnswers, isHindi, isStale, profileSourceText, questionsFor, setEnglishSpelling, visibleQuestions } from "../profile.js";
import useQuestions from "../useQuestions.js";
import LoadError from "./LoadError.jsx";

/** Every answer, where it came from, how it is stored, and a clear way to delete it. */
export default function ProfileReview({ lang, who, profile, setProfile, switcher, onDelete }) {
  const s = t(lang);
  const { questions, error, retry } = useQuestions();
  const [askDelete, setAskDelete] = useState(false);
  const [deleted, setDeleted] = useState(false);

  // Answers saved in Hindi letters: suggest an English spelling, and ask before using it.
  const [spellings, setSpellings] = useState({}); // Hindi text -> English spelling
  const inHindi = lang === "en"
    ? ["name", "guardian_name", "address", "college", "course"].filter((id) => isHindi(profile.fields[id]?.value))
    : [];
  const todo = inHindi.filter((id) => !(profile.fields[id].value in spellings)).join(" ");
  useEffect(() => {
    if (!todo) return;
    for (const id of todo.split(" ")) {
      const text = profile.fields[id].value;
      parseAnswer(id, text)
        .then((r) => setSpellings((x) => ({ ...x, [text]: r.ok && r.original ? r.value : null })))
        .catch(() => {}); // the Hindi stays, and they can still change it
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [todo]);

  if (deleted) {
    return (
      <section className="step">
        <p className="panel" role="status">
          <span aria-hidden="true">✓ </span>
          {who === "parent" ? s.deletedParent : s.deleted}
        </p>
        <div className="button-stack">
          <a className="btn btn-primary" href="#/profile">{who === "parent" ? s.startParent : s.makeProfileButton}</a>
          <a className="btn btn-outline" href="#/">{s.home}</a>
        </div>
      </section>
    );
  }
  if (error) return <LoadError lang={lang} message={s.networkError} onRetry={retry} />;
  if (!questions) return <p className="status">{s.loading}</p>;

  const fields = profile.fields;
  const visible = visibleQuestions(questionsFor(who, questions.profile), fields);
  const stale = visible.filter((q) => fields[q.id] && isStale(q.id, fields[q.id]));

  return (
    <section>
      {switcher}
      <h1>{who === "parent" ? s.profileTitleParent : s.profileTitle}</h1>

      <div className="panel panel-help">
        <p className="storage-status">
          <span aria-hidden="true">{profile.consent ? "🔒 " : "⏳ "}</span>
          {profile.consent ? s.savedHere : s.notSaved}
        </p>
        <button
          type="button"
          className="btn btn-outline"
          onClick={() => setProfile((p) => ({ ...p, consent: !p.consent }))}
        >
          {profile.consent ? s.stopSaving : s.startSaving}
        </button>
      </div>

      {stale.length > 0 && (
        <div className="panel panel-note" role="alert">
          <h2>
            <span aria-hidden="true">⚠ </span>
            {s.staleTitle}
          </h2>
          <p>{s.staleText}</p>
          <ul>
            {stale.map((q) => (
              <li key={q.id}>
                <a href={`#/profile/edit/${q.id}`}>{pick(q.short, lang)}</a>
              </li>
            ))}
          </ul>
        </div>
      )}

      {!hasAnswers(profile) && <p className="intro">{s.emptyProfile}</p>}

      <dl className="answer-list">
        {visible.map((q) => {
          const f = fields[q.id];
          const latin = inHindi.includes(q.id) ? spellings[f.value] : null;
          return (
            <div key={q.id} className="answer-row">
              <dt>{pick(q.short, lang)}</dt>
              <dd>
                {f ? (
                  <>
                    <span className="answer-value">{latin || (lang === "hi" && f.hi) || displayValue(q, f.value, lang)}</span>
                    {latin ? (
                      <>
                        <span className="answer-source">{s.spellingSuggested(f.value)}</span>
                        <button type="button" className="btn btn-primary btn-small-primary" onClick={() => setProfile((p) => setEnglishSpelling(p, q.id, latin))}>
                          {s.spellingYes}
                          <span className="sr-only">: {pick(q.short, lang)}</span>
                        </button>
                      </>
                    ) : (
                      <span className="answer-source">{profileSourceText(f, lang)}</span>
                    )}
                  </>
                ) : (
                  <span className="answer-missing">{s.notAnswered}</span>
                )}
                <a className="btn btn-small" href={`#/profile/edit/${q.id}`}>
                  {f ? s.change : s.answer}
                  <span className="sr-only">: {pick(q.short, lang)}</span>
                </a>
              </dd>
            </div>
          );
        })}
      </dl>

      <div className="button-stack">
        {hasAnswers(profile) && <a className="btn btn-primary" href="#/matches">{s.seeMatches}</a>}
        {visible.some((q) => !fields[q.id]) && (
          <a className={`btn ${hasAnswers(profile) ? "btn-outline" : "btn-primary"}`} href="#/profile">{hasAnswers(profile) ? s.continueProfile : who === "parent" ? s.startParent : s.makeProfileButton}</a>
        )}
        <a className="btn btn-outline" href="#/profile/document">{s.checkWithDocument}</a>
      </div>

      <div className="danger-zone">
        {askDelete ? (
          <div className="panel" role="alertdialog" aria-labelledby="delete-q">
            <p id="delete-q" className="big-text-plain">{who === "parent" ? s.deleteConfirmParent : s.deleteConfirm}</p>
            <div className="button-stack">
              <button
                type="button"
                className="btn btn-danger"
                onClick={() => {
                  onDelete();
                  setDeleted(true);
                }}
              >
                {s.deleteYes}
              </button>
              <button type="button" className="btn btn-outline" onClick={() => setAskDelete(false)}>
                {s.deleteNo}
              </button>
            </div>
          </div>
        ) : (
          <button type="button" className="btn btn-danger-outline" onClick={() => setAskDelete(true)}>
            <span aria-hidden="true">🗑 </span>
            {who === "parent" ? s.deleteProfileParent : s.deleteProfile}
          </button>
        )}
      </div>
    </section>
  );
}
