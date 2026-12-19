import { useCallback, useEffect, useState } from "react";
import { fetchSchemes } from "../api.js";
import { pick, t } from "../i18n.js";
import LastDate from "./LastDate.jsx";
import LoadError from "./LoadError.jsx";
import MoreSchemes from "./MoreSchemes.jsx";

export function categoryLabel(category, lang) {
  const s = t(lang);
  return category === "old_age" ? s.forOldAge : s.forStudents;
}

/** The schemes for one group of people, one short row each. */
export default function SchemeList({ lang, category }) {
  const s = t(lang);
  const [schemes, setSchemes] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    setError(false);
    setSchemes(null);
    fetchSchemes().then(setSchemes).catch(() => setError(true));
  }, []);

  useEffect(load, [load]);

  if (error) return <LoadError lang={lang} message={s.loadError} onRetry={load} />;
  if (!schemes) return <p className="status">{s.loading}</p>;

  return (
    <section>
      <h1>{s.navSchemes}</h1>
      <nav className="tabs" aria-label={s.navSchemes}>
        {["student", "old_age"].map((c) => (
          <a key={c} className="tab" href={`#/schemes/${c}`} aria-current={c === category ? "page" : undefined}>
            {categoryLabel(c, lang)}
          </a>
        ))}
      </nav>
      <p className="intro">{s.canFill}</p>
      <ul className="row-list">
        {schemes
          .filter((scheme) => scheme.category === category)
          .map((scheme) => (
            <li key={scheme.id}>
              <a className="row-link" href={`#/scheme/${scheme.id}`}>
                <span>
                  <span className="row-name">{pick(scheme.short_name, lang)}</span>
                  <span className="row-state">{pick(scheme.benefit, lang)}</span>
                  {scheme.last_date && <LastDate scheme={scheme} lang={lang} />}
                </span>
                <span aria-hidden="true">→</span>
              </a>
            </li>
          ))}
      </ul>
      <MoreSchemes key={category} lang={lang} category={category} />
    </section>
  );
}
