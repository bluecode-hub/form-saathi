import { useCallback, useEffect, useState } from "react";
import { fetchBrowseScheme } from "../api.js";
import { pick, t } from "../i18n.js";
import AskScheme from "./AskScheme.jsx";
import BackLink from "./BackLink.jsx";
import Fold from "./Fold.jsx";
import LoadError from "./LoadError.jsx";
import ShareButton, { appLink } from "./ShareButton.jsx";

/** One of the extra schemes, only for reading: it has no form here. */
export default function MoreDetail({ id, lang }) {
  const s = t(lang);
  const [scheme, setScheme] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    setError(null);
    setScheme(null);
    fetchBrowseScheme(id)
      .then(setScheme)
      .catch((e) => setError(e.status === 404 ? "notFound" : "loadError"));
  }, [id]);

  useEffect(load, [load]);

  if (error) return <LoadError lang={lang} message={s[error]} onRetry={error === "loadError" ? load : null} />;
  if (!scheme) return <p className="status">{s.loading}</p>;

  const text = scheme[lang] || scheme.en;
  const list = (items) => (
    <ul className="rule-list">
      {items.map((item, i) => (
        <li key={i}>{item}</li>
      ))}
    </ul>
  );

  return (
    <article className="detail" lang={scheme[lang] ? lang : "en"}>
      <BackLink lang={lang} href={`#/schemes/${scheme.category}`} />
      <h1>{text.name}</h1>
      <span className="tag" lang={lang}>{scheme.state ? pick(scheme.state, lang) : s.allIndia}</span>
      <p className="intro">{text.summary}</p>

      <section className="panel panel-note" lang={lang}>
        <p>
          <span aria-hidden="true">⚠ </span>
          <strong>{s.checkOfficial}</strong> {lang === "hi" && (scheme.hi ? s.translated : s.onlyEnglish)}
        </p>
        <a className="btn btn-primary btn-wide" href={scheme.url} target="_blank" rel="noopener noreferrer">
          {s.openOfficial} <span className="sr-only">{s.opensNewTab}</span>
        </a>
      </section>

      <section className="panel">
        <h2 lang={lang}>{s.benefit}</h2>
        {list(text.benefit)}
      </section>
      <div lang={lang}>
        <AskScheme lang={lang} schemeId={scheme.id} example={s.askExampleMoney}>
          <p>{s.askSeeRules}</p>
        </AskScheme>
      </div>
      <Fold title={s.whoCanApply}>{list(text.rules)}</Fold>
      <div lang={lang}>
        <ShareButton
          lang={lang}
          lines={[`*${text.name}*`, text.summary, "", `${s.shareSee} ${appLink(`#/more/${scheme.id}`)}`, `${s.shareOfficial} ${scheme.url}`]}
        />
      </div>
      {scheme.more && <p className="hint" lang={lang}>{s.moreOnOfficial}</p>}
    </article>
  );
}
