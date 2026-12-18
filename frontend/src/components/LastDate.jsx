import { daysUntil, formatDate, pick, t } from "../i18n.js";

export default function LastDate({ scheme, lang }) {
  const s = t(lang);
  if (!scheme.last_date) {
    return (
      <p className="last-date">
        <strong>{s.lastDate}:</strong> {pick(scheme.last_date_note, lang)}
      </p>
    );
  }
  const left = daysUntil(scheme.last_date);
  return (
    <p className="last-date">
      <strong>{s.lastDate}:</strong> {formatDate(scheme.last_date, lang)}{" "}
      <span className={left < 0 ? "badge badge-closed" : "badge badge-soon"}>
        {left < 0 ? s.closed : s.daysLeft(left)}
      </span>
    </p>
  );
}
