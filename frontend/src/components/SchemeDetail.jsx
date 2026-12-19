import { useCallback, useEffect, useState } from "react";
import { fetchScheme } from "../api.js";
import { formatDate, pick, t } from "../i18n.js";
import AskScheme from "./AskScheme.jsx";
import BackLink from "./BackLink.jsx";
import Fold from "./Fold.jsx";
import LastDate from "./LastDate.jsx";
import LoadError from "./LoadError.jsx";
import NeedHelp from "./NeedHelp.jsx";
import ShareButton, { appLink } from "./ShareButton.jsx";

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

  const backLink = <BackLink lang={lang} href={scheme ? `#/schemes/${scheme.category}` : "#/schemes"} />;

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
      <h1>{pick(scheme.name, lang)}</h1>
      <p className="intro">{pick(scheme.summary, lang)}</p>

      <section className="panel">
        <h2>{s.benefit}</h2>
        <p className="big-text">{pick(scheme.benefit, lang)}</p>
        <LastDate scheme={scheme} lang={lang} />
        {scheme.form_filling && (
          <a className="btn btn-primary btn-wide" href={`#/apply/${scheme.id}`}>
            {s.fillForm}
          </a>
        )}
      </section>

      <AskScheme lang={lang} schemeId={scheme.id}>
        <a className="btn btn-primary btn-wide" href="#/matches">{s.seeMatches}</a>
      </AskScheme>

      <Fold title={s.whoCanApply}>
        <ul className="rule-list">
          {scheme.rules.map((rule, i) => (
            <li key={i}>{pick(rule, lang)}</li>
          ))}
        </ul>
      </Fold>

      {scheme.documents?.length > 0 && (
        <Fold title={s.keepReady}>
          <ul className="rule-list">
            {scheme.documents.map((d, i) => (
              <li key={i}>{pick(d, lang)}</li>
            ))}
          </ul>
        </Fold>
      )}

      {scheme.notes.length > 0 && (
        <Fold title={s.goodToKnow}>
          {scheme.notes.map((note, i) => (
            <p key={i}>{pick(note, lang)}</p>
          ))}
        </Fold>
      )}

      <Fold title={s.howToApply}>
        <p>{pick(scheme.how_to_apply, lang)}</p>
        {scheme.apply_url && (
          <a className="btn btn-outline" href={scheme.apply_url} target="_blank" rel="noopener noreferrer">
            {s.openApply} <span className="sr-only">{s.opensNewTab}</span>
          </a>
        )}
      </Fold>

      <ShareButton
        lang={lang}
        lines={[
          `*${pick(scheme.name, lang)}*`,
          pick(scheme.benefit, lang),
          scheme.last_date ? `${s.lastDate}: ${formatDate(scheme.last_date, lang)}` : null,
          "",
          `${s.shareSee} ${appLink(`#/scheme/${scheme.id}`)}`,
          `${s.shareOfficial} ${scheme.apply_url || scheme.details_url}`,
        ]}
      />

      <NeedHelp scheme={scheme} lang={lang} />

      <p className="checked-on">{scheme.checked_on ? s.checkedOn(formatDate(scheme.checked_on, lang)) : s.checkOfficial}</p>
    </article>
  );
}
