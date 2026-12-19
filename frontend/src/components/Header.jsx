import { t } from "../i18n.js";
import HelpButton from "./HelpButton.jsx";
import Logo from "./Logo.jsx";
import MainNav from "./MainNav.jsx";

export default function Header({ lang, page, onSwitch }) {
  const s = t(lang);
  return (
    <header className="header">
      <div className="container container-wide header-inner">
        <a href="#/" className="brand">
          <Logo />
          <span>
            <span className="brand-name">{s.appName}</span>
            <span className="brand-tagline">{s.tagline}</span>
          </span>
        </a>
        <MainNav lang={lang} page={page} />
        <HelpButton lang={lang} page={page} />
        <button
          type="button"
          className="btn btn-outline lang-switch"
          onClick={onSwitch}
          aria-label={s.switchToLabel}
          lang={lang === "hi" ? "en" : "hi"}
        >
          {s.switchTo}
        </button>
      </div>
    </header>
  );
}
