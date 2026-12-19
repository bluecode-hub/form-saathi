// The profile belongs to the person. It is kept only on their own device,
// and only after they agree. Nothing here is sent anywhere to be stored.
//
// Shape: {
//   consent: true | false | null,
//   fields: { [id]: { value, hi, source, updated_at } },          source: "typed" | "about" | "document:<kind>" | "form:<scheme>"
//     hi: how they gave it in Hindi. "value" is then the English spelling, for the forms.
//   schemeAnswers: { [scheme]: { [question]: { value, updated_at } } }
//   plan: { chosen: [scheme] | null, done: { [item]: true } }    the checklist
// }
//   consent null  = not asked yet
//   consent false = use it now, but do not save it on this device

import { formatAmount, formatDate, formatTimestamp, pick, t } from "./i18n.js";

// Two separate profiles: the person's own, and one they make for a parent.
const KEYS = { me: "formSaathi.profile.v1", parent: "formSaathi.profile.parent.v1" };

// Rule 10: ask again about income and course if they are more than 6 months old.
export const STALE_FIELDS = ["income", "course"];
const STALE_MS = 182 * 24 * 60 * 60 * 1000;

export const EMPTY_PROFILE = { consent: null, fields: {}, schemeAnswers: {}, plan: { chosen: null, done: {} } };

export function loadProfile(who) {
  try {
    const data = JSON.parse(localStorage.getItem(KEYS[who]));
    if (data && data.version === 1 && data.fields && typeof data.fields === "object") {
      return { consent: true, fields: data.fields, schemeAnswers: data.schemeAnswers || {}, plan: data.plan || EMPTY_PROFILE.plan };
    }
  } catch {
    // A broken saved profile is treated as no profile.
  }
  return EMPTY_PROFILE;
}

/** Save only with consent. Without it, make sure nothing is left behind. */
export function persistProfile(who, profile) {
  if (profile.consent === true) {
    const { fields, schemeAnswers, plan } = profile;
    localStorage.setItem(KEYS[who], JSON.stringify({ version: 1, fields, schemeAnswers, plan }));
  } else {
    localStorage.removeItem(KEYS[who]);
  }
}

export function deleteSavedProfile(who) {
  localStorage.removeItem(KEYS[who]);
}

export function setField(profile, id, value, source = "typed", hindi) {
  return {
    ...profile,
    fields: { ...profile.fields, [id]: { value, ...(hindi && { hi: hindi }), source, updated_at: new Date().toISOString() } },
  };
}

export const isHindi = (value) => typeof value === "string" && /[\u0900-\u097F]/.test(value);

/** Only the spelling is new, so where the answer came from and its date stay the same. */
export function setEnglishSpelling(profile, id, latin) {
  const old = profile.fields[id];
  return { ...profile, fields: { ...profile.fields, [id]: { ...old, value: latin, hi: old.value } } };
}

export function shownName(profile, lang) {
  const name = profile.fields.name;
  return (lang === "hi" && name?.hi) || name?.value;
}

export function isVisible(question, fields) {
  if (!question.show_if) return true;
  return Object.entries(question.show_if).every(([k, v]) => fields[k]?.value === v);
}

export function visibleQuestions(questions, fields) {
  return questions.filter((q) => isVisible(q, fields));
}

/** The profile questions for this person. For a parent they say "their", and leave out college. */
export function questionsFor(who, questions) {
  if (who !== "parent") return questions;
  return questions.filter((q) => q.label_parent).map((q) => ({ ...q, label: q.label_parent, who }));
}

/** What the eligibility rules see. A parent's profile is never a student's. */
export function matchValues(who, questions, fields) {
  const values = profileValues(questionsFor(who, questions), fields);
  return who === "parent" ? { ...values, is_student: "no" } : values;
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

/**
 * Scheme answers by question. The same question id means the same question in every
 * scheme, so "Is your college approved by AICTE?" is asked once. The newest answer counts.
 */
export function sharedAnswers(profile) {
  const out = {};
  for (const answers of Object.values(profile.schemeAnswers || {})) {
    for (const [id, a] of Object.entries(answers)) {
      if (!out[id] || a.updated_at > out[id].updated_at) out[id] = a;
    }
  }
  return out;
}

/** Scheme answers as plain values for these schemes, for matching. */
export function schemeAnswerValues(profile, schemeIds) {
  const values = Object.fromEntries(Object.entries(sharedAnswers(profile)).map(([k, v]) => [k, v.value]));
  return Object.fromEntries(schemeIds.map((id) => [id, values]));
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
  if (src === "example") return s.fromExample;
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
