import { t } from "../i18n.js";

/** Asked before anything is saved. Saying no still lets the person continue. */
export default function ConsentStep({ lang, who, onChoose }) {
  const s = t(lang);
  return (
    <section className="step">
      <h1>{who === "parent" ? s.consentTitleParent : s.consentTitle}</h1>
      <p className="big-text-plain">{who === "parent" ? s.consentTextParent : s.consentText}</p>
      <p className="panel panel-note">
        <span aria-hidden="true">ⓘ </span>
        {s.consentShared}
      </p>
      <div className="button-stack">
        <button type="button" className="btn btn-primary" onClick={() => onChoose(true)}>
          {s.consentYes}
        </button>
        <button type="button" className="btn btn-outline" onClick={() => onChoose(false)}>
          {s.consentNo}
        </button>
      </div>
    </section>
  );
}
