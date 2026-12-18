import { useEffect, useMemo, useState } from "react";
import { fetchForm, fetchScheme, submitPractice } from "../api.js";
import { pick, t } from "../i18n.js";
import { displayValue } from "../profile.js";
import useQuestions from "../useQuestions.js";
import LoadError from "./LoadError.jsx";

/** Always shown in both languages, at the top and bottom of the practice page. */
function DemoBanner() {
  return (
    <div className="demo-banner" role="note">
      <strong lang="en">{t("en").demoBanner}</strong>
      <span aria-hidden="true"> · </span>
      <strong lang="hi">{t("hi").demoBanner}</strong>
    </div>
  );
}

/**
 * A practice application. It sends nothing anywhere.
 * Its reference numbers always start with DEMO-.
 */
export default function Practice({ lang, formId }) {
  const s = t(lang);
  const { questions } = useQuestions();
  const [form, setForm] = useState(null);
  const [scheme, setScheme] = useState(null);
  const [state, setState] = useState("loading"); // loading | ready | expired | error
  const [reference, setReference] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetchForm(formId)
      .then(async (f) => {
        setForm(f);
        setScheme(await fetchScheme(f.scheme_id));
        setState("ready");
      })
      .catch((e) => setState(e.status === 404 ? "expired" : "error"));
  }, [formId]);

  const byId = useMemo(() => {
    if (!questions) return {};
    const out = Object.fromEntries(questions.profile.map((q) => [q.id, q]));
    for (const [sid, list] of Object.entries(questions.schemes)) {
      for (const q of list) out[`${sid}.${q.id}`] = q;
    }
    return out;
  }, [questions]);

  async function submit() {
    setBusy(true);
    try {
      const r = await submitPractice(formId);
      setReference(r.reference);
    } catch {
      setState("error");
    } finally {
      setBusy(false);
    }
  }

  let body;
  if (state === "expired") {
    body = (
      <p className="panel">
        {s.practiceExpired} <a href="#/matches">{s.seeMatches}</a>
      </p>
    );
  } else if (state === "error") {
    body = <LoadError lang={lang} message={s.networkError} onRetry={() => window.location.reload()} />;
  } else if (state === "loading" || !questions) {
    body = <p className="status">{s.loading}</p>;
  } else {
    body = (
      <>
        <h1>
          {s.practiceTitle}: {pick(scheme.short_name, lang)}
        </h1>
        <p className="intro">{s.practiceIntro}</p>
        {form.missing.length > 0 && <p className="hint">{s.practiceMissing}</p>}

        <div className="practice-sheet">
          {form.fields.map((f) => (
            <div key={f.id} className="practice-field">
              <span className="practice-label">{pick(f.short, lang)}</span>
              <span className="practice-box">{"value" in f ? displayValue(byId[f.id], f.value, lang) : "—"}</span>
            </div>
          ))}
        </div>

        {reference ? (
          <section className="panel panel-cta" role="status">
            <h2>✓ {s.practiceDone}</h2>
            <p>
              {s.practiceReference} <strong className="demo-ref">{reference}</strong>
            </p>
            <p>{s.practiceNothingSent}</p>
            <div className="button-stack">
              <a className="btn btn-primary" href={scheme.apply_url || scheme.details_url} target="_blank" rel="noopener noreferrer">
                {s.openOfficial} <span className="sr-only">{s.opensNewTab}</span>
              </a>
              <a className="btn btn-outline" href={`#/apply/${form.scheme_id}/${form.id}`}>
                {s.backToReview}
              </a>
            </div>
          </section>
        ) : (
          <div className="button-stack">
            <button type="button" className="btn btn-primary" onClick={submit} disabled={busy}>
              {s.practiceSubmit}
            </button>
            <a className="btn btn-outline" href={`#/apply/${form.scheme_id}/${form.id}`}>
              {s.backToReview}
            </a>
          </div>
        )}
      </>
    );
  }

  return (
    <div className="practice">
      <DemoBanner />
      {body}
      <DemoBanner />
    </div>
  );
}
