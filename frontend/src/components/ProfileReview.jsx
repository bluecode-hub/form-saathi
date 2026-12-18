import { useState } from "react";
import { pick, t } from "../i18n.js";
import { displayValue, hasAnswers, isStale, profileSourceText, visibleQuestions } from "../profile.js";
import useQuestions from "../useQuestions.js";
import LoadError from "./LoadError.jsx";

/** Every answer, where it came from, how it is stored, and a clear way to delete it. */
export default function ProfileReview({ lang, profile, setProfile, onDelete }) {
  const s = t(lang);
  const { questions, error, retry } = useQuestions();
  const [askDelete, setAskDelete] = useState(false);
  const [deleted, setDeleted] = useState(false);

  if (deleted) {
    return (
      <section className="step">
        <p className="panel" role="status">
          <span aria-hidden="true">✓ </span>
          {s.deleted}
        </p>
        <div className="button-stack">
          <a className="btn btn-primary" href="#/profile">{s.makeProfileButton}</a>
          <a className="btn btn-outline" href="#/">{s.back}</a>
        </div>
      </section>
    );
  }
  if (error) return <LoadError lang={lang} message={s.networkError} onRetry={retry} />;
  if (!questions) return <p className="status">{s.loading}</p>;

  const fields = profile.fields;
  const visible = visibleQuestions(questions.profile, fields);
  const stale = visible.filter((q) => fields[q.id] && isStale(q.id, fields[q.id]));

  return (
    <section>
      <h1>{s.profileTitle}</h1>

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
          return (
            <div key={q.id} className="answer-row">
              <dt>{pick(q.short, lang)}</dt>
              <dd>
                {f ? (
                  <>
                    <span className="answer-value">{displayValue(q, f.value, lang)}</span>
                    <span className="answer-source">{profileSourceText(f, lang)}</span>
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
        <a className="btn btn-primary" href="#/matches">{s.seeMatches}</a>
        <a className="btn btn-outline" href="#/profile/document">{s.checkWithDocument}</a>
      </div>

      <div className="danger-zone">
        {askDelete ? (
          <div className="panel" role="alertdialog" aria-labelledby="delete-q">
            <p id="delete-q" className="big-text-plain">{s.deleteConfirm}</p>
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
            {s.deleteProfile}
          </button>
        )}
      </div>
    </section>
  );
}
