import { t } from "../i18n.js";
import { canGoBack } from "../nav.js";

/** Goes to the screen they came from. "href" is used if this was the first screen. */
export default function BackLink({ lang, href }) {
  return (
    <a
      href={href}
      className="back-link"
      lang={lang}
      onClick={(e) => {
        if (!canGoBack()) return;
        e.preventDefault();
        window.history.back();
      }}
    >
      <span aria-hidden="true">← </span>
      {t(lang).backButton}
    </a>
  );
}
