import { useCallback, useEffect, useState } from "react";
import { fetchQuestions, fetchSchemes, matchProfile } from "../api.js";
import { downloadReminder } from "../calendar.js";
import { daysUntil, formatDate, pick, t } from "../i18n.js";
import { hasAnswers, matchValues, schemeAnswerValues } from "../profile.js";
import BackLink from "./BackLink.jsx";
import LastDate from "./LastDate.jsx";
import LoadError from "./LoadError.jsx";
import ShareButton, { appLink } from "./ShareButton.jsx";
import Icon from "./Icon.jsx";

/**
 * A checklist for the schemes that may fit: what to find out, which papers to
 * collect and what to apply for. It comes from the same fixed rules as the
 * matches, not from AI. Ticks are saved with the profile.
 */
export default function Plan({ lang, who, profile, setProfile, switcher }) {
  const s = t(lang);
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const answered = hasAnswers(profile);

  const load = useCallback(() => {
    if (!answered) return;
    setError(false);
    Promise.all([fetchQuestions(), fetchSchemes()])
      .then(async ([questions, schemes]) => {
        const result = await matchProfile(
          matchValues(who, questions.profile, profile.fields),
          schemeAnswerValues(profile, schemes.map((x) => x.id))
        );
        setData({ schemes, result });
      })
      .catch(() => setError(true));
    // Ticking an item changes the profile, but not the match.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [answered, who, profile.fields, profile.schemeAnswers]);

  useEffect(load, [load]);

  const top = (
    <>
      <BackLink lang={lang} href="#/matches" />
      {switcher}
      <h1>{s.planTitle}</h1>
    </>
  );
  if (!answered) {
    return (
      <section>
        {top}
        <p className="big-text-plain">{who === "parent" ? s.needParentFirst : s.needProfileFirst}</p>
        <a className="btn btn-primary" href="#/profile">{who === "parent" ? s.startParent : s.makeProfileButton}</a>
      </section>
    );
  }
  if (error) return <LoadError lang={lang} message={s.networkError} onRetry={load} />;
  if (!data) return <p className="status">{s.loading}</p>;

  const byId = Object.fromEntries(data.schemes.map((x) => [x.id, x]));
  const nameOf = (id) => pick(byId[id].short_name, lang);
  const possible = data.result.results.filter((r) => r.status !== "not_eligible" && byId[r.scheme_id]);

  if (possible.length === 0) {
    return (
      <section>
        {top}
        <p className="big-text-plain">{s.planNone}</p>
        <a className="btn btn-primary" href="#/schemes">{s.seeAllSchemes}</a>
      </section>
    );
  }

  // Start with the schemes that fit every rule. If there are none, all that may match.
  const sure = possible.filter((r) => r.status === "may_be_eligible");
  const chosen = profile.plan.chosen ?? (sure.length ? sure : possible).map((r) => r.scheme_id);
  const mine = possible
    .filter((r) => chosen.includes(r.scheme_id))
    .sort((a, b) => (byId[a.scheme_id].last_date || "9").localeCompare(byId[b.scheme_id].last_date || "9"));
  const { done } = profile.plan;
  const setPlan = (change) => setProfile((p) => ({ ...p, plan: { ...p.plan, ...change(p.plan) } }));
  const choose = (id) =>
    setPlan(() => ({ chosen: chosen.includes(id) ? chosen.filter((x) => x !== id) : [...chosen, id] }));

  // The same paper for two schemes is one item.
  const papers = new Map();
  for (const r of mine) {
    for (const d of byId[r.scheme_id].documents || []) {
      // "Disability certificate, if you have one" is the same paper as "Disability certificate".
      const key = d.en.split(", if ")[0];
      if (!papers.has(key)) papers.set(key, { text: d, names: [] });
      const paper = papers.get(key);
      if (d.en === key) paper.text = d;
      paper.names.push(nameOf(r.scheme_id));
    }
  }
  const noList = mine.filter((r) => !byId[r.scheme_id].documents?.length).map((r) => nameOf(r.scheme_id));
  const unknown = mine.filter((r) => r.status === "may_match");
  const keys = [...[...papers.keys()].map((k) => `paper:${k}`), ...mine.map((r) => `apply:${r.scheme_id}`)];
  const ticked = keys.filter((k) => done[k]).length;

  const item = (key, label, small) => (
    <label className={`todo${done[key] ? " is-done" : ""}`}>
      <input
        type="checkbox"
        checked={Boolean(done[key])}
        onChange={(e) => {
          const on = e.target.checked;
          setPlan((plan) => ({ done: { ...plan.done, [key]: on } }));
        }}
      />
      <span>
        <span className="todo-text">{label}</span>
        {small && <span className="row-state">{small}</span>}
      </span>
    </label>
  );

  const step = { n: 0 };
  const heading = (text) => <h2>{`${(step.n += 1)}. ${text}`}</h2>;

  return (
    <section>
      {top}
      {possible.length > 1 && (
        <div className="chips" role="group" aria-label={s.planFor}>
          <p className="field-label">{s.planFor}</p>
          {possible.map(({ scheme_id: id }) => (
            <button key={id} type="button" className="chip" aria-pressed={chosen.includes(id)} onClick={() => choose(id)}>
              <span aria-hidden="true">{chosen.includes(id) ? "✓ " : "+ "}</span>
              {nameOf(id)}
            </button>
          ))}
        </div>
      )}

      {data.result.only_one && chosen.includes("csss") && chosen.includes("pragati") && (
        <p className="panel panel-note">
          <span aria-hidden="true">ⓘ </span>
          {pick(data.result.only_one, lang)}
        </p>
      )}

      {mine.length === 0 ? (
        <p className="big-text-plain">{s.planChoose}</p>
      ) : (
        <>
          <p className="headline" role="status">
            {ticked === keys.length ? s.planAllDone : s.planProgress(ticked, keys.length)}
          </p>
          <progress className="plan-bar" value={ticked} max={keys.length} aria-label={s.planTitle} />

          {unknown.length > 0 && (
            <section className="panel">
              {heading(s.planFindOut)}
              {unknown.map((r) => (
                <div key={r.scheme_id} className="plan-part">
                  <strong>{nameOf(r.scheme_id)}</strong>
                  <ul className="rule-list">
                    {r.checks
                      .filter((c) => c.status === "unknown")
                      .map((c) => (
                        <li key={c.id}>{pick(c.text, lang)}</li>
                      ))}
                  </ul>
                  <a className="btn btn-small" href={`#/apply/${r.scheme_id}`}>
                    {s.answerNow}
                    <span className="sr-only">: {nameOf(r.scheme_id)}</span>
                  </a>
                </div>
              ))}
            </section>
          )}

          {papers.size + noList.length > 0 && (
            <section className="panel">
              {heading(s.planPapers)}
              {[...papers].map(([key, p]) => (
                <div key={key}>
                  {item(`paper:${key}`, pick(p.text, lang), mine.length > 1 ? s.planPaperFor(p.names.join(", ")) : null)}
                </div>
              ))}
              <a className="btn btn-outline btn-wide" href={mine.length === 1 ? `#/papers/${mine[0].scheme_id}` : "#/papers"}>
                <Icon name="search" />&nbsp;
                {s.papersTitle}
              </a>
              {noList.length > 0 && <p className="hint">{s.planNoList(noList.join(", "))}</p>}
            </section>
          )}

          <section className="panel">
            {heading(s.planApply)}
            {mine.map(({ scheme_id: id }) => {
              const scheme = byId[id];
              const official = scheme.apply_url || scheme.details_url;
              return (
                <div key={id} className="plan-part">
                  {item(`apply:${id}`, s.planApplied(nameOf(id)))}
                  <LastDate scheme={scheme} lang={lang} />
                  <div className="button-stack">
                    <a className="btn btn-primary" href={`#/apply/${id}`}>{s.fillFormShort}</a>
                    {scheme.last_date && daysUntil(scheme.last_date) >= 0 && (
                      <button
                        type="button"
                        className="btn btn-outline"
                        onClick={() =>
                          downloadReminder({
                            id,
                            title: `${s.lastDate}: ${nameOf(id)}`,
                            note: `${s.planConfirmDate} ${official}`,
                            date: scheme.last_date,
                          })
                        }
                      >
                        <Icon name="clock" />&nbsp;
                        {s.planRemind}
                      </button>
                    )}
                    <a className="btn btn-quiet" href={official} target="_blank" rel="noopener noreferrer">
                      {s.openOfficial} <span className="sr-only">{s.opensNewTab}</span>
                    </a>
                  </div>
                </div>
              );
            })}
          </section>
        </>
      )}
      {mine.length > 0 && (
        <ShareButton
          lang={lang}
          label={s.sharePlan}
          lines={[
            `*${s.planTitle}*`,
            ...mine.map(({ scheme_id: id }) => {
              const last = byId[id].last_date;
              return `${nameOf(id)}${last ? ` (${s.lastDate}: ${formatDate(last, lang)})` : ""}`;
            }),
            "",
            papers.size ? `${s.planPapers}:` : null,
            ...[...papers].filter(([key]) => !done[`paper:${key}`]).map(([, p]) => `☐ ${pick(p.text, lang)}`),
            "",
            appLink(""),
          ]}
        />
      )}
      <p className="hint">{s.matchNote}</p>
    </section>
  );
}
