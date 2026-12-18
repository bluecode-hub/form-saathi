import { pick, t } from "../i18n.js";

export default function NeedHelp({ scheme, lang }) {
  const s = t(lang);
  return (
    <section className="panel panel-help" aria-labelledby="need-help">
      <h2 id="need-help">
        <span aria-hidden="true">? </span>
        {s.needHelp}
      </h2>
      <p>{pick(scheme.help_text, lang)}</p>
      <div className="button-stack">
        {scheme.help_url && (
          <a className="btn btn-outline" href={scheme.help_url} target="_blank" rel="noopener noreferrer">
            {s.helpDesk} <span className="sr-only">{s.opensNewTab}</span>
          </a>
        )}
        <a className="btn btn-outline" href={scheme.details_url} target="_blank" rel="noopener noreferrer">
          {s.openOfficial} <span className="sr-only">{s.opensNewTab}</span>
        </a>
      </div>
      <p className="not-govt">{s.notGovt}</p>
    </section>
  );
}
