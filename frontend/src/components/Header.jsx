import { t } from "../i18n.js";

export default function Header({ lang, onSwitch }) {
  const s = t(lang);
  return (
    <header className="header">
      <div className="container header-inner">
        <a href="#/" className="brand">
          <span className="brand-name">{s.appName}</span>
          <span className="brand-tagline">{s.tagline}</span>
        </a>
        <button
          type="button"
          className="btn btn-outline lang-switch"
          onClick={onSwitch}
          aria-label={s.switchToLabel}
          lang={lang === "hi" ? "en" : "hi"}
        >
          <span aria-hidden="true">अ/A&nbsp;&nbsp;</span>
          {s.switchTo}
        </button>
      </div>
    </header>
  );
}
