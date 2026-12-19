import { t } from "../i18n.js";
import { shownName } from "../profile.js";
import Icon from "./Icon.jsx";

/** Whose profile is open: the person's own, or their parent's. They are kept apart. */
export default function PersonTabs({ lang, who, onSwitch }) {
  const s = t(lang);
  return (
    <div className="tabs tabs-who" role="group" aria-label={s.whoTitle}>
      {[
        ["me", "user", s.whoMe],
        ["parent", "elder", s.whoParent],
      ].map(([id, icon, label]) => (
        <button key={id} type="button" className="tab" aria-pressed={who === id} onClick={() => onSwitch(id)}>
          <Icon name={icon} size={20} />&nbsp;
          {label}
        </button>
      ))}
    </div>
  );
}

/** A reminder on question pages, so answers do not go into the wrong profile. */
export function PersonNote({ lang, profile }) {
  return (
    <p className="person-note">
      <span aria-hidden="true">🧓 </span>
      {t(lang).whoNote(shownName(profile, lang))}
    </p>
  );
}
