import { t } from "../i18n.js";
import Icon from "./Icon.jsx";

const PART = {
  home: "home",
  list: "schemes", scheme: "schemes", more: "schemes",
  matches: "matches", plan: "matches", papers: "matches", apply: "matches", practice: "matches",
  review: "profile", profile: "profile", about: "profile", document: "profile",
};

/** The same four places on every page: at the bottom on a phone, at the top on a laptop. */
export default function MainNav({ lang, page }) {
  const s = t(lang);
  const items = [
    ["home", "#/", "home", s.home],
    ["schemes", "#/schemes", "list", s.navSchemes],
    ["matches", "#/matches", "star", s.navForMe],
    ["profile", "#/profile/review", "user", s.navProfile],
  ];
  return (
    <nav className="main-nav" aria-label={s.navLabel}>
      {items.map(([id, href, icon, label]) => (
        <a key={id} href={href} className="nav-item" aria-current={PART[page] === id ? "page" : undefined}>
          <span className="nav-icon"><Icon name={icon} /></span>
          {label}
        </a>
      ))}
    </nav>
  );
}
