import { useCallback, useEffect, useState } from "react";
import { fetchSchemes } from "../api.js";
import { pick, t } from "../i18n.js";
import LastDate from "./LastDate.jsx";
import LoadError from "./LoadError.jsx";
import ProfileCard from "./ProfileCard.jsx";

export function categoryLabel(category, lang) {
  const s = t(lang);
  return category === "old_age" ? s.forOldAge : s.forStudents;
}

export default function SchemeList({ lang, profile }) {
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
      <ProfileCard lang={lang} profile={profile} />
      <h1>{s.schemesTitle}</h1>
      <p className="intro">{s.schemesIntro}</p>
      <ul className="card-list">
        {schemes.map((scheme) => (
          <li key={scheme.id}>
            <a className="card card-link" href={`#/scheme/${scheme.id}`}>
              <span className="tag">{categoryLabel(scheme.category, lang)}</span>
              <h2 className="card-title">{pick(scheme.short_name, lang)}</h2>
              <p className="card-summary">{pick(scheme.summary, lang)}</p>
              <p className="card-benefit">
                <strong>{s.benefit}:</strong> {pick(scheme.benefit, lang)}
              </p>
              <LastDate scheme={scheme} lang={lang} />
              <span className="card-more">
                {s.readMore} <span aria-hidden="true">→</span>
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
