import { t } from "../i18n.js";
import Icon from "./Icon.jsx";

/** Opens WhatsApp with a message ready. The person picks who gets it, and can change it first. */
export default function ShareButton({ lang, lines, label }) {
  const s = t(lang);
  return (
    <a
      className="btn btn-outline btn-wide share"
      href={`https://wa.me/?text=${encodeURIComponent(lines.filter((x) => x !== null).join("\n"))}`}
      target="_blank"
      rel="noopener noreferrer"
    >
      <Icon name="share" />&nbsp;
      {label || s.share} <span className="sr-only">{s.opensNewTab}</span>
    </a>
  );
}

/** The page of one scheme in this app. It holds nothing about the person. */
export const appLink = (hash) => `${window.location.origin}/${hash}`;
