import { t } from "../i18n.js";

export default function StatusBadge({ status, lang, left }) {
  const s = t(lang);
  const [icon, label, cls] = {
    may_be_eligible: ["✓", s.statusEligible, "status-yes"],
    may_match: ["?", left === 0 ? s.statusCheck : left ? s.statusLeft(left) : s.statusMayMatch, "status-maybe"],
    not_eligible: ["✗", s.statusNo, "status-no"],
  }[status];
  return (
    <p className={`status-badge ${cls}`}>
      <span aria-hidden="true">{icon} </span>
      {label}
    </p>
  );
}
