// The profile belongs to the person. It is kept only on their own device,
// and only after they agree. Nothing here is sent anywhere to be stored.
//
// Shape: {
//   consent: true | false | null,
//   fields: { [id]: { value, source, updated_at } },            source: "typed" | "about" | "document:<kind>" | "form:<scheme>"
//   schemeAnswers: { [scheme]: { [question]: { value, updated_at } } }
// }
//   consent null  = not asked yet
//   consent false = use it now, but do not save it on this device

import { formatAmount, formatDate, formatTimestamp, pick, t } from "./i18n.js";

const KEY = "formSaathi.profile.v1";

// Rule 10: ask again about income and course if they are more than 6 months old.
export const STALE_FIELDS = ["income", "course"];
const STALE_MS = 182 * 24 * 60 * 60 * 1000;

export const EMPTY_PROFILE = { consent: null, fields: {}, schemeAnswers: {} };

export function loadProfile() {
  try {
    const data = JSON.parse(localStorage.getItem(KEY));
    if (data && data.version === 1 && data.fields && typeof data.fields === "object") {
      return { consent: true, fields: data.fields, schemeAnswers: data.schemeAnswers || {} };
    }
  } catch {
    // A broken saved profile is treated as no profile.
  }
  return EMPTY_PROFILE;
}

/** Save only with consent. Without it, make sure nothing is left behind. */
export function persistProfile(profile) {
  if (profile.consent === true) {
    localStorage.setItem(KEY, JSON.stringify({ version: 1, fields: profile.fields, schemeAnswers: profile.schemeAnswers || {} }));
  } else {
    localStorage.removeItem(KEY);
  }
}

export function deleteSavedProfile() {
  localStorage.removeItem(KEY);
}

export function setField(profile, id, value, source = "typed") {
  return {
    ...profile,
    fields: { ...profile.fields, [id]: { value, source, updated_at: new Date().toISOString() } },
  };
}

export function isVisible(question, fields) {
  if (!question.show_if) return true;
  return Object.entries(question.show_if).every(([k, v]) => fields[k]?.value === v);
}

export function visibleQuestions(questions, fields) {
  return questions.filter((q) => isVisible(q, fields));
}

/** Only the answers to questions that apply to this person, e.g. no college for non-students. */
export function profileValues(questions, fields) {
  const out = {};
  for (const q of visibleQuestions(questions, fields)) {
    if (fields[q.id]) out[q.id] = fields[q.id].value;
  }
  return out;
}

export function isStale(id, field, now = new Date()) {
  return STALE_FIELDS.includes(id) && now - new Date(field.updated_at) > STALE_MS;
}

export function hasAnswers(profile) {
  return Object.keys(profile.fields).length > 0;
}

/** How a saved value is shown to the person. */
export function displayValue(question, value, lang) {
  if (value === undefined || value === null) return "";
  if (question.options) {
    const opt = question.options.find((o) => String(o.value) === String(value));
    if (opt) return pick(opt.label, lang);
  }
  if (question.type === "amount") return formatAmount(value, lang);
  if (question.type === "date") return formatDate(value, lang);
  return String(value);
}

/** What goes back in the text box when someone changes an answer. */
export function editableText(question, value) {
  if (value === undefined || value === null) return "";
  if (question.type === "date") {
    const [y, m, d] = value.split("-");
    return `${d}/${m}/${y}`;
  }
  return String(value);
}

export function setSchemeAnswer(profile, schemeId, questionId, value) {
  const current = profile.schemeAnswers?.[schemeId] || {};
  return {
    ...profile,
    schemeAnswers: {
      ...profile.schemeAnswers,
      [schemeId]: { ...current, [questionId]: { value, updated_at: new Date().toISOString() } },
    },
  };
}

/** Scheme answers as plain values, for matching. */
export function schemeAnswerValues(profile) {
  const out = {};
  for (const [scheme, answers] of Object.entries(profile.schemeAnswers || {})) {
    out[scheme] = Object.fromEntries(Object.entries(answers).map(([k, v]) => [k, v.value]));
  }
  return out;
}

/**
 * The profile as a new form should see it. Income and course saved more than
 * 6 months ago are left out, so the form asks about them again (rule 10).
 */
export function profileForForm(profile, now = new Date()) {
  const out = {};
  for (const [id, field] of Object.entries(profile.fields)) {
    if (!isStale(id, field, now)) out[id] = field;
  }
  return out;
}

function documentText(source, updatedAt, lang) {
  const s = t(lang);
  const kind = source.slice("document:".length);
  return s.fromDocument(s.docKinds[kind] || kind, updatedAt ? formatTimestamp(updatedAt, lang) : "");
}

/** Where a profile value came from, in words. */
export function profileSourceText(field, lang) {
  const s = t(lang);
  const src = field.source || "typed";
  const when = field.updated_at ? formatTimestamp(field.updated_at, lang) : "";
  if (src.startsWith("document:")) return documentText(src, field.updated_at, lang);
  if (src.startsWith("form:")) return s.fromForm(when);
  if (src === "about") return s.fromAbout(when);
  return s.typedOn(when);
}

/** Where a value in a form came from, in words. */
export function formSourceText(field, lang) {
  const s = t(lang);
  if (field.source === "profile") {
    if (field.origin && field.origin.startsWith("document:")) {
      return documentText(field.origin, field.updated_at, lang);
    }
    return s.srcProfile;
  }
  if (field.source === "earlier") return s.srcEarlier;
  if (field.source === "form") return s.srcForm;
  return "";
}
