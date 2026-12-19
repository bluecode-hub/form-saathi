import { t } from "../i18n.js";
import Logo from "./Logo.jsx";

// First screen: both languages are shown at once, so anyone can read it.
export default function LanguageChooser({ onChoose }) {
  return (
    <main className="chooser">
      <div className="container">
        <Logo size={84} />
        <h1 className="chooser-title">
          <span lang="hi">{t("hi").appName}</span>
          <span lang="en">{t("en").appName}</span>
        </h1>
        <p className="chooser-tagline">
          <span lang="hi">{t("hi").tagline}</span>
          <span lang="en">{t("en").tagline}</span>
        </p>
        <p className="chooser-question">
          <span lang="hi">{t("hi").chooseLanguage}</span> · <span lang="en">{t("en").chooseLanguage}</span>
        </p>
        <div className="chooser-buttons">
          <button type="button" className="btn btn-sun btn-huge" lang="hi" onClick={() => onChoose("hi")}>
            हिन्दी
          </button>
          <button type="button" className="btn btn-sun btn-huge" lang="en" onClick={() => onChoose("en")}>
            English
          </button>
        </div>
        <p className="chooser-note">
          <span lang="hi">{t("hi").notGovt}</span>
          <br />
          <span lang="en">{t("en").notGovt}</span>
        </p>
      </div>
    </main>
  );
}
