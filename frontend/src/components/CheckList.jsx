import { pick, t } from "../i18n.js";

const ICON = { pass: "✓", fail: "✗", unknown: "?" };

/** Why a scheme matches or not: each rule with its result, in words as well as a sign. */
export default function CheckList({ checks, lang }) {
  const s = t(lang);
  return (
    <ul className="check-list">
      {checks.map((c) => (
        <li key={c.id} className={`check check-${c.status}`}>
          <span className="check-icon" aria-hidden="true">{ICON[c.status]}</span>
          <span className="sr-only">
            {{ pass: s.checkPass, fail: s.checkFail, unknown: s.checkUnknown }[c.status]}:{" "}
          </span>
          {pick(c.text, lang)}
        </li>
      ))}
    </ul>
  );
}
