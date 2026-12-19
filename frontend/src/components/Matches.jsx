import { useCallback, useEffect, useState } from "react";
import { fetchQuestions, fetchSchemes, matchProfile } from "../api.js";
import { pick, t } from "../i18n.js";
import { hasAnswers, matchValues, schemeAnswerValues } from "../profile.js";
import CheckList from "./CheckList.jsx";
import ExtraCard from "./ExtraCard.jsx";
import Fold from "./Fold.jsx";
import StatusBadge from "./StatusBadge.jsx";
import LoadError from "./LoadError.jsx";
import Icon from "./Icon.jsx";

const ORDER = { may_be_eligible: 0, may_match: 1, not_eligible: 2 };

/** Checks the profile against every scheme at once, with fixed rules. */
export default function Matches({ lang, who, profile, switcher }) {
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
          matchValues(who, questions.profile, profile.fields),
          schemeAnswerValues(profile, schemes.map((x) => x.id))
        );
        setData({ questions, schemes, result });
      })
      .catch(() => setError(true));
  }, [answered, who, profile.fields, profile.schemeAnswers]);

  useEffect(load, [load]);

  if (!answered) {
    return (
      <section className="step">
        {switcher}
        <h1>{who === "parent" ? s.matchesTitleParent : s.matchesTitle}</h1>
        <p className="big-text-plain">{who === "parent" ? s.needParentFirst : s.needProfileFirst}</p>
        <a className="btn btn-primary" href="#/profile">{who === "parent" ? s.startParent : s.makeProfileButton}</a>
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

  // The extra schemes from the dataset go in the same list and the same count.
  const extra = result.more?.results ?? [];
  const usual = extra.filter((m) => !m.special);
  const special = extra.filter((m) => m.special);
  const eligible = counts.may_be_eligible + usual.filter((m) => m.status === "may_be_eligible").length;
  const mayMatch = counts.may_match + usual.filter((m) => m.status === "may_match").length;
  const extraCard = (m) => <ExtraCard key={m.id} lang={lang} who={who} scheme={m} shortName={shortName} />;

  const card = (r) => {
    const possible = r.status !== "not_eligible";
    const profileMissing = possible ? r.missing.filter((id) => !id.includes(".")) : [];
    return (
      <li key={r.scheme_id} className={`card match-card match-${r.status}`}>
        <h2 className="card-title">{pick(byId[r.scheme_id]?.short_name, lang)}</h2>
        <StatusBadge who={who} status={r.status} lang={lang} left={r.questions_left} />
        {possible && (
          <a className="btn btn-primary btn-wide" href={`#/apply/${r.scheme_id}`}>
            {s.fillFormShort}
          </a>
        )}
        <Fold title={s.seeWhy} className="fold-plain">
          <CheckList checks={r.checks} lang={lang} />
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
      {switcher}
      <h1>{who === "parent" ? s.matchesTitleParent : s.matchesTitle}</h1>
      <p className="headline">{(who === "parent" ? s.matchHeadlineParent : s.matchHeadline)(eligible, mayMatch, counts.total + (result.more?.checked ?? 0))}</p>
      {counts.may_be_eligible + counts.may_match > 0 && (
        <a className="btn btn-outline btn-wide" href="#/plan">
          <Icon name="checklist" />&nbsp;
          {s.planOpen}
        </a>
      )}

      {result.only_one && (
        <p className="panel panel-note">
          <span aria-hidden="true">ⓘ </span>
          {pick(result.only_one, lang)}
        </p>
      )}

      {result.more?.needs_pin > 0 && (
        <div className="panel panel-note">
          <p>{s.needsPin}</p>
          <a className="btn btn-small" href="#/profile/edit/pin">
            {s.answerNow}: {pick(shortName.pin, lang)}
          </a>
        </div>
      )}

      <ul className="card-list">
        {["may_be_eligible", "may_match"].flatMap((status) => [
          ...results.filter((r) => r.status === status).map(card),
          ...usual.filter((m) => m.status === status).map(extraCard),
        ])}
      </ul>
      {special.length > 0 && (
        <Fold title={s.specialSchemes(special.length)} className="">
          <ul className="card-list">{special.map(extraCard)}</ul>
        </Fold>
      )}
      {counts.not_eligible > 0 && (
        <Fold title={s.notMatching} className="">
          <ul className="card-list">{results.filter((r) => r.status === "not_eligible").map(card)}</ul>
        </Fold>
      )}

      <p className="hint">{s.matchNote}</p>
      <a className="btn btn-quiet" href="#/schemes">{s.seeAllSchemes}</a>
    </section>
  );
}
