/** A calendar file for one last date, with reminders 7 and 2 days before. It is made on the device. */
export function calendarText({ id, title, note, date }, now = new Date()) {
  const next = new Date(`${date}T00:00:00Z`);
  next.setUTCDate(next.getUTCDate() + 1);
  const plain = (iso) => iso.slice(0, 10).replaceAll("-", "");
  const safe = (text) => text.replace(/([\\;,])/g, "\\$1").replace(/\s+/g, " ");
  const alarm = (days) => ["BEGIN:VALARM", "ACTION:DISPLAY", `DESCRIPTION:${safe(title)}`, `TRIGGER:-P${days}D`, "END:VALARM"];
  return [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Form Saathi//EN",
    "BEGIN:VEVENT",
    `UID:${id}-${plain(date)}@form-saathi`,
    `DTSTAMP:${now.toISOString().replace(/[-:]|\.\d+/g, "")}`,
    `DTSTART;VALUE=DATE:${plain(date)}`,
    `DTEND;VALUE=DATE:${plain(next.toISOString())}`,
    `SUMMARY:${safe(title)}`,
    `DESCRIPTION:${safe(note)}`,
    ...alarm(7), ...alarm(2),
    "END:VEVENT", "END:VCALENDAR", "",
  ].join("\r\n");
}

export function downloadReminder(event) {
  const url = URL.createObjectURL(new Blob([calendarText(event)], { type: "text/calendar" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: `${event.id}-last-date.ics` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
