import { pick, t } from "../i18n.js";
import CheckList from "./CheckList.jsx";
import Fold from "./Fold.jsx";
import StatusBadge from "./StatusBadge.jsx";

/** A matching scheme from the dataset. It has no form here, so it opens its details page. */
export default function ExtraCard({ lang, who, scheme: m, shortName }) {
  const s = t(lang);
  return (
    <li className={`card match-card match-${m.status}`}>
      <h2 className="card-title">{pick(m.name, lang)}</h2>
      <span className="tag">{m.state ? pick(m.state, lang) : s.allIndia}</span>
      <StatusBadge who={who} status={m.status} lang={lang} look />
      <a className="btn btn-primary btn-wide" href={`#/more/${m.id}`}>
        {s.readMore}
        <span className="sr-only">: {pick(m.name, lang)}</span>
      </a>
      <Fold title={s.seeWhy} className="fold-plain">
        <CheckList checks={m.checks} lang={lang} />
        {m.missing.map((id) => (
          <a key={id} className="btn btn-small" href={`#/profile/edit/${id}`}>
            {s.answerNow}: {pick(shortName[id], lang)}
          </a>
        ))}
        {m.ask.length > 0 && (
          <>
            <p className="field-label">{s.checkYourself}</p>
            <ul className="rule-list">
              {m.ask.map((rule, i) => (
                <li key={i}>{pick(rule, lang)}</li>
              ))}
            </ul>
          </>
        )}
        {m.more && <p className="hint">{s.moreOnOfficial}</p>}
      </Fold>
    </li>
  );
}
