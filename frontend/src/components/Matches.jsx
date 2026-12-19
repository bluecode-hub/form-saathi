import { useCallback, useEffect, useState } from "react";
import { fetchQuestions, fetchSchemes, matchProfile } from "../api.js";
import { pick, t } from "../i18n.js";
import { hasAnswers, profileValues, schemeAnswerValues } from "../profile.js";
import Fold from "./Fold.jsx";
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
          schemeAnswerValues(profile, schemes.map((x) => x.id))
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
  const results = [...result.results].sort((a, b) => ORDER[a.status] - ORDER[b.status] || a.questions_left - b.questions_left);

  const card = (r) => {
    const possible = r.status !== "not_eligible";
    const profileMissing = possible ? r.missing.filter((id) => !id.includes(".")) : [];
    return (
      <li key={r.scheme_id} className={`card match-card match-${r.status}`}>
        <h2 className="card-title">{pick(byId[r.scheme_id]?.short_name, lang)}</h2>
        <StatusBadge status={r.status} lang={lang} left={r.questions_left} />
        {possible && (
          <a className="btn btn-primary btn-wide" href={`#/apply/${r.scheme_id}`}>
            {s.fillFormShort}
          </a>
        )}
        <Fold title={s.seeWhy} className="fold-plain">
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
          {profileMissing.map((id) => (
            <a key={id} className="btn btn-small" href={`#/profile/edit/${id}`}>
              {s.answerNow}: {pick(shortName[id], lang)}
            </a>
          ))}
          <a className="card-more" href={`#/scheme/${r.scheme_id}`}>
            {s.readMore} <span aria-hidden="true">→</span>
          </a>
        </Fold>
      </li>
    );
  };

  return (
    <section>
      <h1>{s.matchesTitle}</h1>
      <p className="headline">{s.matchHeadline(counts.may_be_eligible, counts.may_match, counts.total)}</p>

      {result.only_one && (
        <p className="panel panel-note">
          <span aria-hidden="true">ⓘ </span>
          {pick(result.only_one, lang)}
        </p>
      )}

      <ul className="card-list">
        {results.filter((r) => r.status !== "not_eligible").map(card)}
      </ul>
      {counts.not_eligible > 0 && (
        <Fold title={s.notMatching(counts.not_eligible)} className="">
          <ul className="card-list">{results.filter((r) => r.status === "not_eligible").map(card)}</ul>
        </Fold>
      )}

      <p className="hint">{s.matchNote}</p>
      <a className="btn btn-quiet" href="#/schemes">{s.seeAllSchemes}</a>
    </section>
  );
}
