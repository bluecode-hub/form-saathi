import { useCallback, useEffect, useMemo, useState } from "react";
import { createForm, fetchForm, fetchScheme, pdfUrl, saveFormAnswer } from "../api.js";
import { pick, t } from "../i18n.js";
import { go } from "../nav.js";
import { profileForForm, questionsFor, setField, setSchemeAnswer, sharedAnswers } from "../profile.js";
import useQuestions from "../useQuestions.js";
import FormPreview from "./FormPreview.jsx";
import LoadError from "./LoadError.jsx";
import QuestionStep from "./QuestionStep.jsx";
import StatusBadge from "./StatusBadge.jsx";
import Icon from "./Icon.jsx";

// Profile details typed into a form but not added to the profile, by scheme. Kept only
// while the page is open, so leaving a form for another page does not lose them.
const typedHere = {}; // by person and scheme
export function forgetFormAnswers(who) {
  Object.keys(typedHere)
    .filter((k) => k.startsWith(`${who}/`))
    .forEach((k) => delete typedHere[k]);
}

/**
 * Fills one scheme's form from the profile, then asks only for what is missing.
 * Questions on one side, the form filling in on the other (below on a phone).
 */
export default function FormFill({ lang, who, schemeId, formId, profile, setProfile, onSwitch }) {
  const s = t(lang);
  const { questions, error: qError, retry } = useQuestions();
  const [scheme, setScheme] = useState(null);
  const [form, setForm] = useState(null);
  const [error, setError] = useState(false);
  const [notice, setNotice] = useState(null);
  const [skipped, setSkipped] = useState(() => new Set());
  const [editing, setEditing] = useState(null);
  const [profileChoice, setProfileChoice] = useState(null); // "added" | "declined"
  const [toAsk, setToAsk] = useState(0); // how many details were missing when the form opened

  const mine = `${who}/${schemeId}`;

  // A form starts from the profile as it is when the form opens.
  const start = useCallback(() => {
    setError(false);
    return createForm(schemeId, profileForForm(profile), sharedAnswers(profile))
      .then(async (f) => {
        for (const id of f.missing.filter((x) => x in (typedHere[mine] || {}))) {
          const r = await saveFormAnswer(f.id, id, typedHere[mine][id]);
          if (r.ok) f = r.form;
        }
        setForm(f);
        setToAsk(f.missing.length);
      })
      .catch(() => setError(true));
    // Only restart when the scheme changes, not on every profile edit.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [schemeId]);

  useEffect(() => {
    fetchScheme(schemeId).then(setScheme).catch(() => setError(true));
    if (formId) {
      // Coming back to a form already being filled (e.g. from the practice page).
      fetchForm(formId)
        .then((f) => (f.scheme_id === schemeId ? setForm(f) : start()))
        .catch(() => start());
    } else {
      start();
    }
  }, [schemeId, formId, start]);

  // Every question this form can ask, with ids like "income" or "csss.regular_degree".
  const byId = useMemo(() => {
    if (!questions) return {};
    const out = Object.fromEntries([...questions.profile, ...questionsFor(who, questions.profile)].map((q) => [q.id, q]));
    for (const [sid, list] of Object.entries(questions.schemes)) {
      for (const q of list) out[`${sid}.${q.id}`] = { ...q, id: `${sid}.${q.id}` };
    }
    return out;
  }, [questions, who]);

  if (qError || error) {
    return <LoadError lang={lang} message={s.networkError} onRetry={qError ? retry : () => window.location.reload()} />;
  }
  if (!questions || !scheme || !form) return <p className="status">{s.loading}</p>;

  // A scholarship is the student's own: do not fill it with a parent's details.
  if (who === "parent" && scheme.category === "student") {
    return (
      <section className="step">
        <h1>{pick(scheme.short_name, lang)}</h1>
        <p className="big-text-plain">{s.studentOnlyForm}</p>
        <button type="button" className="btn btn-primary" onClick={() => onSwitch("me")}>{s.whoSwitchMe}</button>
      </section>
    );
  }

  const fieldById = Object.fromEntries(form.fields.map((f) => [f.id, f]));
  const pending = form.missing.filter((id) => !skipped.has(id));
  const currentId = editing || pending[0] || null;
  const missingCount = form.total - form.filled;

  async function save(fieldId, value) {
    let r;
    try {
      r = await saveFormAnswer(form.id, fieldId, value);
    } catch (e) {
      if (e.status === 404) {
        // The form was closed after 24 hours: start again from the profile.
        setNotice(s.formExpired);
        await start();
        return null;
      }
      throw e;
    }
    if (!r.ok) return r.error;
    setForm(r.form);
    setNotice(null);
    if (fieldId.includes(".")) {
      // Scheme answers are kept with the profile, so this scheme's questions are not asked again.
      setProfile((p) => setSchemeAnswer(p, schemeId, fieldId.split(".")[1], value));
    } else {
      typedHere[mine] = { ...typedHere[mine], [fieldId]: value };
      setProfileChoice(null); // a new profile answer: ask again whether to add it
    }
    if (editing) setEditing(null);
    return null;
  }

  // New answers to profile questions that other forms could reuse.
  const reusable = form.fields.filter(
    (f) => !f.id.includes(".") && f.source === "form" && profile.fields[f.id]?.value !== f.value
  );

  function addToProfile() {
    setProfile((p) => reusable.reduce((acc, f) => setField(acc, f.id, f.value, `form:${schemeId}`), p));
    setProfileChoice("added");
  }

  const header = (
    <header className="form-header">
      <a href={`#/scheme/${schemeId}`} className="back-link">
        <span aria-hidden="true">← </span>
        {pick(scheme.short_name, lang)}
      </a>
      <h1>{s.formTitle(pick(scheme.short_name, lang))}</h1>
      <p className="headline" aria-live="polite">
        {s.haveDetails(form.filled, form.total)} {missingCount > 0 ? s.needMore(missingCount) : s.allDetails}
      </p>
      {notice && (
        <p className="panel panel-note" role="status">
          {notice}
        </p>
      )}
    </header>
  );

  // ---- asking for missing details
  if (currentId) {
    const q = byId[currentId];
    const field = fieldById[currentId];
    return (
      <div className="apply-layout">
        <div className="apply-main">
          {header}
          <QuestionStep
            key={currentId}
            question={q}
            lang={lang}
            savedValue={field?.value ?? (field?.needs_english ? profile.fields[currentId]?.value : undefined)}
            englishOnly
            note={field?.needs_english ? s.englishNote : null}
            part={editing ? null : [Math.max(1, toAsk - pending.length + 1), Math.max(toAsk, pending.length)]}
            progress={editing ? null : s.questionOf(Math.max(1, toAsk - pending.length + 1), Math.max(toAsk, pending.length))}
            onSave={(value) => save(currentId, value)}
            onSkip={() => (editing ? setEditing(null) : setSkipped(new Set(skipped).add(currentId)))}
            onBack={() => (editing ? setEditing(null) : go("#/matches"))}
            backLabel={editing ? s.backToReview : null}
          />
        </div>
        <aside className="apply-side">
          <FormPreview form={form} questions={byId} lang={lang} currentId={currentId} skipped={skipped} />
        </aside>
      </div>
    );
  }

  // ---- final review
  const result = form.eligibility;
  const officialUrl = scheme.apply_url || scheme.details_url;
  return (
    <div className="apply-review">
      {header}

      <section className="panel">
        <h2>{s.ruleCheck}</h2>
        <StatusBadge who={who} status={result.status} lang={lang} left={result.questions_left} />
        <ul className="check-list">
          {result.checks
            .filter((c) => c.status !== "pass")
            .map((c) => (
              <li key={c.id} className={`check check-${c.status}`}>
                <span className="check-icon" aria-hidden="true">{c.status === "fail" ? "✗" : "?"}</span>
                {pick(c.text, lang)}
              </li>
            ))}
        </ul>
        <p className="hint">{s.matchNote}</p>
      </section>

      {reusable.length > 0 && profileChoice !== "declined" && (
        <section className="panel panel-cta">
          {profileChoice === "added" ? (
            <p role="status">✓ {s.addedToProfile}</p>
          ) : (
            <>
              <h2>{s.addToProfileTitle}</h2>
              <p>{s.addToProfileText}</p>
              <ul>
                {reusable.map((f) => (
                  <li key={f.id}>{pick(f.short, lang)}</li>
                ))}
              </ul>
              <div className="button-stack">
                <button type="button" className="btn btn-primary" onClick={addToProfile}>
                  {s.addToProfileYes}
                </button>
                <button type="button" className="btn btn-outline" onClick={() => setProfileChoice("declined")}>
                  {s.addToProfileNo}
                </button>
              </div>
            </>
          )}
        </section>
      )}

      <h2>{s.reviewTitle}</h2>
      <p className="hint">{s.reviewIntro}</p>
      <FormPreview
        form={form}
        questions={byId}
        lang={lang}
        skipped={skipped}
        title={false}
        onEdit={(id) => {
          setEditing(id);
          window.scrollTo(0, 0);
        }}
      />

      <section className="panel">
        <div className="button-stack">
          <a className="btn btn-primary" href={pdfUrl(form.id)} download>
            <span aria-hidden="true">⬇ </span>
            {s.downloadPdf}
          </a>
          <a className="btn btn-outline" href={`#/papers/${schemeId}`}>
            <Icon name="search" />&nbsp;
            {s.papersTitle}
          </a>
          <a className="btn btn-outline" href={officialUrl} target="_blank" rel="noopener noreferrer">
            {s.openOfficial} <span className="sr-only">{s.opensNewTab}</span>
          </a>
          <a className="btn btn-quiet" href={`#/practice/${form.id}`}>
            {s.tryPractice}
          </a>
          <a className="btn btn-quiet" href="#/plan">
            {s.planOpen}
          </a>
          <a className="btn btn-quiet" href="#/matches">
            {s.anotherScheme}
          </a>
        </div>
        <p className="hint">{s.pdfNote}</p>
      </section>
    </div>
  );
}
