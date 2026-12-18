import { useEffect, useState } from "react";
import { checkDocument, checkPhoto, fetchSampleDocuments } from "../api.js";
import { pick, t } from "../i18n.js";
import { preparePhoto } from "../photo.js";
import { displayValue, setField } from "../profile.js";
import useQuestions from "../useQuestions.js";
import LoadError from "./LoadError.jsx";

/**
 * Compares a document with the profile. When they differ, the person chooses.
 * Nothing from the document is saved unless the person taps to save it.
 */
export default function DocumentCheck({ lang, profile, setProfile }) {
  const s = t(lang);
  const { questions, error: qError, retry } = useQuestions();
  const [samples, setSamples] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [photoError, setPhotoError] = useState(null); // a key in i18n.js
  // field id -> "document" | "kept" | "skipped"
  const [decided, setDecided] = useState({});
  const [showUnresolved, setShowUnresolved] = useState(false);

  useEffect(() => {
    fetchSampleDocuments().then(setSamples).catch(() => setError(true));
  }, []);

  if (qError || error) {
    return <LoadError lang={lang} message={s.networkError} onRetry={() => (qError ? retry() : window.location.reload())} />;
  }
  if (!questions || !samples) return <p className="status">{s.loading}</p>;

  const byId = Object.fromEntries(questions.profile.map((q) => [q.id, q]));

  // check gets the profile values and returns the comparison.
  async function read(check) {
    setBusy(true);
    setPhotoError(null);
    setDecided({});
    setShowUnresolved(false);
    try {
      const values = Object.fromEntries(Object.entries(profile.fields).map(([k, v]) => [k, v.value]));
      setResult(await check(values));
    } catch (e) {
      if (e.photo === "type") setPhotoError("photoWrongType");
      else if (e.photo === "large" || e.status === 413) setPhotoError("photoTooLarge");
      else if (e.status === 422 || e.status === 404) setPhotoError("photoUnreadable");
      else if (e.status === 503) setPhotoError("photoUnavailable");
      else setPhotoError("networkError");
    } finally {
      setBusy(false);
    }
  }

  const readPhoto = (file) => read(async (values) => checkPhoto(await preparePhoto(file), values));

  function takeDocumentValue(item) {
    setProfile((p) => setField(p, item.field, item.document_value, `document:${result.document.kind}`));
    setDecided((d) => ({ ...d, [item.field]: "document" }));
  }

  if (!result) {
    return (
      <section className="step">
        <h1>{s.documentTitle}</h1>
        <p className="intro">{s.documentIntro}</p>
        <p>{s.photoTips}</p>
        {samples.samples_only && (
          <p className="panel panel-note">
            <strong>
              <span aria-hidden="true">⚠ </span>
              {s.photoSamplesOnly}
            </strong>
          </p>
        )}
        <PhotoButton camera icon="📷" label={busy ? s.reading : s.takePhoto} busy={busy} onPhoto={readPhoto} />
        <PhotoButton icon="🖼" label={busy ? s.reading : s.choosePhoto} busy={busy} onPhoto={readPhoto} />
        {photoError && (
          <p className="error-inline" role="alert">
            <span aria-hidden="true">⚠ </span>
            {s[photoError]}
          </p>
        )}
        {!samples.samples_only && (
          <p className="panel panel-note">
            <span aria-hidden="true">ⓘ </span>
            {samples.reads_photos ? s.photoPrivacy : s.photoLocalOnly}
          </p>
        )}
        <h2>{s.orSample}</h2>
        <div className="button-stack">
          {samples.documents.map((doc) => (
            <button key={doc.id} type="button" className="btn btn-outline" disabled={busy} onClick={() => read((values) => checkDocument(doc.id, values))}>
              {s.useDocument(pick(doc.title, lang))}
            </button>
          ))}
        </div>
        {busy && <p className="status" role="status">{s.reading}</p>}
        <a className="back-link" href="#/profile/review">
          <span aria-hidden="true">← </span>
          {s.myProfile}
        </a>
      </section>
    );
  }

  const docTitle = pick(result.document.title, lang);
  const docKind = s.docKinds[result.document.kind] || docTitle;
  const unresolved = result.fields.filter((i) => i.status !== "same" && !decided[i.field]);

  return (
    <section className="step">
      <h1>{s.documentFound(docTitle)}</h1>
      {result.fields.length === 0 && <p className="panel">{s.noDocumentDetails}</p>}

      <ul className="doc-list">
        {result.fields.map((item) => {
          const q = byId[item.field];
          const docValue = displayValue(q, item.document_value, lang);
          const mine = item.profile_value !== undefined ? displayValue(q, item.profile_value, lang) : null;
          const done = decided[item.field];
          return (
            <li key={item.field} className={`panel doc-item doc-${item.status}`}>
              <h2 className="doc-field">{pick(q.short, lang)}</h2>

              {item.status === "same" && (
                <p>
                  <span className="check-icon check-inline" aria-hidden="true">✓</span>
                  <strong>{docValue}</strong> · {s.sameAsYours}
                </p>
              )}

              {item.status === "new" && (
                <>
                  <p className="readback">{docValue}</p>
                  {done ? (
                    <p className="decided" role="status">
                      {done === "document" ? `✓ ${s.chosen}` : s.notAdded}
                    </p>
                  ) : (
                    <>
                      <p>{s.addFromDocument}</p>
                      <div className="button-stack">
                        <button type="button" className="btn btn-primary" onClick={() => takeDocumentValue(item)}>
                          {s.yesAdd}
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline"
                          onClick={() => setDecided((d) => ({ ...d, [item.field]: "skipped" }))}
                        >
                          {s.noThanks}
                        </button>
                      </div>
                    </>
                  )}
                </>
              )}

              {item.status === "different" && (
                <>
                  <p className="mismatch" role={done ? undefined : "alert"}>
                    <span aria-hidden="true">⚠ </span>
                    {s.mismatchQuestion(mine, docKind, docValue)}
                  </p>
                  {done ? (
                    <p className="decided" role="status">
                      ✓ {done === "document" ? `${s.chosen}: ${docValue}` : `${s.keptYours}: ${mine}`}
                    </p>
                  ) : (
                    <div className="option-list">
                      <button
                        type="button"
                        className="btn btn-option"
                        onClick={() => setDecided((d) => ({ ...d, [item.field]: "kept" }))}
                      >
                        {s.keepMine(mine)}
                      </button>
                      <button type="button" className="btn btn-option" onClick={() => takeDocumentValue(item)}>
                        {s.useDocValue(docValue)}
                      </button>
                      <a className="btn btn-option" href={`#/profile/edit/${item.field}`}>
                        {s.neither}
                      </a>
                    </div>
                  )}
                </>
              )}
            </li>
          );
        })}
      </ul>

      {showUnresolved && unresolved.length > 0 && (
        <p className="error-inline" role="alert">
          <span aria-hidden="true">⚠ </span>
          {s.unresolved(unresolved.length)}
        </p>
      )}
      <div className="button-stack">
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => {
            if (unresolved.length > 0 && !showUnresolved) setShowUnresolved(true);
            else window.location.hash = "#/profile/review";
          }}
        >
          {s.doneButton}
        </button>
        <button type="button" className="btn btn-outline" onClick={() => setResult(null)}>
          {s.documentTitle}
        </button>
      </div>
    </section>
  );
}

/**
 * With "camera" it opens the phone's camera straight away. One button for both
 * is not enough: some phones then offer only the gallery. The camera button is
 * hidden on laptops (styles.css), where it would open the same file window.
 */
function PhotoButton({ camera = false, icon, label, busy, onPhoto }) {
  return (
    <label className={`btn btn-wide photo-button ${camera ? "btn-primary photo-camera" : "btn-outline"}${busy ? " is-busy" : ""}`}>
      <span aria-hidden="true">{icon}&nbsp;</span>
      {label}
      <input
        type="file"
        className="sr-only"
        accept="image/*"
        capture={camera ? "environment" : undefined}
        disabled={busy}
        onChange={(e) => {
          const file = e.target.files[0];
          e.target.value = ""; // the same photo can be chosen again
          if (file) onPhoto(file);
        }}
      />
    </label>
  );
}
