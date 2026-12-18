import { useCallback, useEffect, useState } from "react";
import { fetchQuestions, fetchSchemes, matchProfile } from "../api.js";
import { pick, t } from "../i18n.js";
import { hasAnswers, profileValues, schemeAnswerValues } from "../profile.js";
import StatusBadge from "./StatusBadge.jsx";
import LoadError from "./LoadError.jsx";

const ORDER = { may_be_eligible: 0, may_match: 1, not_eligible: 2 };
const ICON = { pass: "✓", fail: "✗", unknown: "?" };

/** Checks the profile against every scheme at once, with fixed rules. */
export default function Matches({ lang, profile }) {
  const s = t(lang);
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const answered = hasAnswers(profile);

  const load = useCallback(() => {
    if (!answered) return;
    setError(false);
    setData(null);
    Promise.all([fetchQuestions(), fetchSchemes()])
      .then(async ([questions, schemes]) => {
        const result = await matchProfile(
          profileValues(questions.profile, profile.fields),
          schemeAnswerValues(profile)
        );
        setData({ questions, schemes, result });
      })
      .catch(() => setError(true));
  }, [answered, profile.fields, profile.schemeAnswers]);

  useEffect(load, [load]);

  if (!answered) {
    return (
      <section className="step">
        <h1>{s.matchesTitle}</h1>
        <p className="big-text-plain">{s.needProfileFirst}</p>
        <a className="btn btn-primary" href="#/profile">{s.makeProfileButton}</a>
      </section>
    );
  }
  if (error) return <LoadError lang={lang} message={s.networkError} onRetry={load} />;
  if (!data) return <p className="status">{s.loading}</p>;

  const { questions, schemes, result } = data;
  const byId = Object.fromEntries(schemes.map((x) => [x.id, x]));
  const shortName = Object.fromEntries(questions.profile.map((q) => [q.id, q.short]));
  const { counts } = result;
  const results = [...result.results].sort((a, b) => ORDER[a.status] - ORDER[b.status]);

  return (
    <section>
      <h1>{s.matchesTitle}</h1>
      <p className="headline">{s.matchHeadline(counts.may_be_eligible, counts.total)}</p>
      {counts.may_match > 0 && <p className="headline-sub">{s.matchMore(counts.may_match)}</p>}

      <ul className="card-list">
        {results.map((r) => {
          const scheme = byId[r.scheme_id];
          const profileMissing = r.missing.filter((id) => !id.includes("."));
          const schemeMissing = r.missing.filter((id) => id.includes("."));
          return (
            <li key={r.scheme_id} className={`card match-card match-${r.status}`}>
              <h2 className="card-title">{pick(scheme?.short_name, lang)}</h2>
              <StatusBadge status={r.status} lang={lang} />
              {r.status === "may_match" && <p className="questions-left">{s.questionsLeft(r.questions_left)}</p>}

              <ul className="check-list">
                {r.checks.map((c) => (
                  <li key={c.id} className={`check check-${c.status}`}>
                    <span className="check-icon" aria-hidden="true">{ICON[c.status]}</span>
                    <span className="sr-only">
                      {{ pass: s.checkPass, fail: s.checkFail, unknown: s.checkUnknown }[c.status]}:{" "}
                    </span>
                    {pick(c.text, lang)}
                  </li>
                ))}
              </ul>

              {r.status !== "not_eligible" && profileMissing.length > 0 && (
                <div className="button-stack">
                  {profileMissing.map((id) => (
                    <a key={id} className="btn btn-small" href={`#/profile/edit/${id}`}>
                      {s.answerNow}: {pick(shortName[id], lang)}
                    </a>
                  ))}
                </div>
              )}
              {r.status !== "not_eligible" && schemeMissing.length > 0 && (
                <p className="hint">{s.schemeQuestionsLater}</p>
              )}

              {r.status !== "not_eligible" && (
                <div className="button-stack">
                  <a className="btn btn-primary" href={`#/apply/${r.scheme_id}`}>
                    {s.fillFormShort}
                  </a>
                </div>
              )}
              <a className="card-more" href={`#/scheme/${r.scheme_id}`}>
                {s.readMore} <span aria-hidden="true">→</span>
              </a>
            </li>
          );
        })}
      </ul>

      <p className="hint">{s.matchNote}</p>
      <div className="button-stack">
        <a className="btn btn-outline" href="#/profile/review">{s.myProfile}</a>
      </div>
    </section>
  );
}
