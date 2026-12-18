import { useCallback, useEffect, useState } from "react";
import { fetchScheme } from "../api.js";
import { formatDate, pick, t } from "../i18n.js";
import LastDate from "./LastDate.jsx";
import LoadError from "./LoadError.jsx";
import NeedHelp from "./NeedHelp.jsx";
import { categoryLabel } from "./SchemeList.jsx";

export default function SchemeDetail({ id, lang }) {
  const s = t(lang);
  const [scheme, setScheme] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    setError(null);
    setScheme(null);
    fetchScheme(id)
      .then(setScheme)
      .catch((e) => setError(e.status === 404 ? "notFound" : "loadError"));
  }, [id]);

  useEffect(load, [load]);

  const backLink = (
    <a href="#/" className="back-link">
      <span aria-hidden="true">← </span>
      {s.back}
    </a>
  );

  if (error) {
    return (
      <>
        {backLink}
        <LoadError lang={lang} message={s[error]} onRetry={error === "loadError" ? load : null} />
      </>
    );
  }
  if (!scheme) return <p className="status">{s.loading}</p>;

  return (
    <article className="detail">
      {backLink}
      <span className="tag">{categoryLabel(scheme.category, lang)}</span>
      <h1>{pick(scheme.name, lang)}</h1>
      <p className="intro">{pick(scheme.summary, lang)}</p>

      <section className="panel">
        <h2>{s.benefit}</h2>
        <p className="big-text">{pick(scheme.benefit, lang)}</p>
        <LastDate scheme={scheme} lang={lang} />
      </section>

      <section className="panel">
        <h2>{s.whoCanApply}</h2>
        <ul className="rule-list">
          {scheme.rules.map((rule, i) => (
            <li key={i}>{pick(rule, lang)}</li>
          ))}
        </ul>
      </section>

      {scheme.notes.length > 0 && (
        <section className="panel panel-note">
          <h2>
            <span aria-hidden="true">ⓘ </span>
            {s.goodToKnow}
          </h2>
          {scheme.notes.map((note, i) => (
            <p key={i}>{pick(note, lang)}</p>
          ))}
        </section>
      )}

      {scheme.form_filling && (
        <section className="panel panel-cta">
          <a className="btn btn-primary btn-wide" href={`#/apply/${scheme.id}`}>
            {s.fillForm}
          </a>
        </section>
      )}

      <section className="panel">
        <h2>{s.howToApply}</h2>
        <p>{pick(scheme.how_to_apply, lang)}</p>
        <div className="button-stack">
          {scheme.apply_url && (
            <a className="btn btn-primary" href={scheme.apply_url} target="_blank" rel="noopener noreferrer">
              {s.openApply} <span className="sr-only">{s.opensNewTab}</span>
            </a>
          )}
          <a className="btn btn-outline" href={scheme.details_url} target="_blank" rel="noopener noreferrer">
            {s.openOfficial} <span className="sr-only">{s.opensNewTab}</span>
          </a>
        </div>
      </section>

      <NeedHelp scheme={scheme} lang={lang} />

      <p className="checked-on">{s.checkedOn(formatDate(scheme.checked_on, lang))}</p>
    </article>
  );
}
