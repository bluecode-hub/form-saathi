import { useEffect, useState } from "react";
import { checkDocument, checkPapers, checkPhoto, fetchSampleDocuments, fetchScheme } from "../api.js";
import { formatDate, pick, t } from "../i18n.js";
import { photoErrorKey, preparePhoto } from "../photo.js";
import { displayValue, matchValues, schemeAnswerValues, setField } from "../profile.js";
import useQuestions from "../useQuestions.js";
import BackLink from "./BackLink.jsx";
import Fold from "./Fold.jsx";
import LoadError from "./LoadError.jsx";
import PhotoButton from "./PhotoButton.jsx";

const MAX = 6;

// Papers already read, by person. Only in this tab's memory, so that changing an answer
// and coming back does not lose them. They are never saved.
const readHere = { me: [], parent: [] };
export function forgetPapers(who) {
  readHere[who] = [];
}

/**
 * Check before you submit: add the papers, and see what differs between them,
 * the answers and the scheme's rules. The person decides what is right.
 */
export default function Papers({ lang, who, schemeId, profile, setProfile }) {
  const s = t(lang);
  const { questions, error: qError, retry } = useQuestions();
  const [samples, setSamples] = useState(null);
  const [scheme, setScheme] = useState(null);
  const [error, setError] = useState(false);
  const [papers, setPapersState] = useState(readHere[who]);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [photoError, setPhotoError] = useState(null);

  const setPapers = (change) => {
    readHere[who] = change(readHere[who]);
    setPapersState(readHere[who]);
  };

  useEffect(() => {
    fetchSampleDocuments().then(setSamples).catch(() => setError(true));
    if (schemeId) fetchScheme(schemeId).then(setScheme).catch(() => setError(true));
  }, [schemeId]);

  // Checked again by itself when a paper is added or an answer changes.
  useEffect(() => {
    if (!questions) return undefined;
    if (papers.length === 0) {
      setResult(null);
      return undefined;
    }
    let current = true;
    checkPapers(
      papers.map(({ kind, fields, issued_on }) => ({ kind, fields, issued_on })),
      matchValues(who, questions.profile, profile.fields),
      schemeId,
      schemeId ? schemeAnswerValues(profile, [schemeId])[schemeId] : {}
    )
      .then((r) => current && setResult({ ...r, papers }))
      .catch(() => current && setPhotoError("networkError"));
    return () => {
      current = false;
    };
  }, [questions, papers, profile, who, schemeId]);

  if (qError || error) {
    return <LoadError lang={lang} message={s.networkError} onRetry={() => (qError ? retry() : window.location.reload())} />;
  }
  if (!questions || !samples || (schemeId && !scheme)) return <p className="status">{s.loading}</p>;

  const byId = Object.fromEntries(questions.profile.map((q) => [q.id, q]));
  const show = (field, value) => displayValue(byId[field], value, lang);

  /** One paper after another, so a bad photo does not lose the good ones. */
  async function add(readers) {
    setBusy(true);
    setPhotoError(null);
    for (const read of readers.slice(0, MAX - readHere[who].length)) {
      try {
        const r = await read();
        const fields = Object.fromEntries(r.fields.map((f) => [f.field, f.document_value]));
        setPapers((all) => [...all, { key: crypto.randomUUID?.() ?? String(Math.random()), kind: r.document.kind, title: r.document.title, fields, issued_on: r.issued_on }]);
      } catch (e) {
        setPhotoError(photoErrorKey(e));
      }
    }
    setBusy(false);
  }
  const addPhotos = (files) => add(files.map((file) => async () => checkPhoto(await preparePhoto(file), {})));

  // Two papers of one kind are told apart by a number.
  const nameIn = (list, i) => {
    const same = list.filter((p) => p.kind === list[i].kind);
    const title = s.docKinds[list[i].kind] || pick(list[i].title, lang);
    return same.length > 1 ? `${title} ${same.indexOf(list[i]) + 1}` : title;
  };

  const full = papers.length >= MAX;
  const verdict = result && {
    fix: ["⚠", s.papersFix(result.to_fix), "verdict-fix"],
    ready: ["✓", s.papersReady, "verdict-ok"],
    more: ["✓", s.papersMore, "verdict-ok"],
    nothing: ["?", s.papersNothing, ""],
  }[result.status];

  return (
    <section className="step">
      <BackLink lang={lang} href={schemeId ? `#/apply/${schemeId}` : "#/plan"} />
      <h1>{s.papersTitle}</h1>
      {scheme && <p className="headline">{pick(scheme.short_name, lang)}</p>}
      {papers.length === 0 && <p className="intro">{s.papersIntro}</p>}

      {papers.length > 0 && (
        <ul className="paper-list">
          {papers.map((p, i) => (
            <li key={p.key}>
              <span>
                <span aria-hidden="true">📄 </span>
                <strong>{nameIn(papers, i)}</strong>
              </span>
              <button type="button" className="btn btn-small" disabled={busy} onClick={() => setPapers((all) => all.filter((x) => x !== p))}>
                {s.papersRemove}
                <span className="sr-only">: {nameIn(papers, i)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}

      {busy && <p className="status" role="status">{s.reading}</p>}
      {photoError && (
        <p className="error-inline" role="alert">
          <span aria-hidden="true">⚠ </span>
          {s[photoError]}
        </p>
      )}

      {verdict && !busy && (
        <div aria-live="polite">
          <p className={`verdict ${verdict[2]}`}>
            <span aria-hidden="true">{verdict[0]} </span>
            {verdict[1]}
          </p>

          <ol className="fix-list">
            {result.different.map((d) => {
              const mine = d.said.find((x) => x.paper === null);
              const others = mine ? [...new Set(d.said.filter((x) => x.paper !== null).map((x) => x.value))].filter((v) => v !== mine.value) : [];
              return (
                <li key={d.field} className="panel">
                  <h2>{s.papersDiffer(pick(byId[d.field].short, lang))}</h2>
                  <dl className="said">
                    {d.said.map((x, i) => (
                      <div key={i}>
                        <dt>{x.paper === null ? s.papersYourAnswer : nameIn(result.papers, x.paper)}</dt>
                        <dd>{show(d.field, x.value)}</dd>
                      </div>
                    ))}
                  </dl>
                  <p>{s.papersWhich}</p>
                  {others.map((value) => (
                    <button
                      key={value}
                      type="button"
                      className="btn btn-outline"
                      onClick={() => {
                        const from = result.papers[d.said.find((x) => x.value === value && x.paper !== null).paper];
                        setProfile((p) => setField(p, d.field, value, `document:${from.kind}`));
                      }}
                    >
                      {s.papersChange(show(d.field, value))}
                    </button>
                  ))}
                </li>
              );
            })}
            {result.rules.map((r) => (
              <li key={r.id} className="panel">
                <h2>{s.papersRule}</h2>
                <p>{pick(r.text, lang)}</p>
              </li>
            ))}
          </ol>

          {result.old.map((o) => (
            <p key={o.paper} className="panel panel-note">
              <span aria-hidden="true">ⓘ </span>
              {s.papersOld(nameIn(result.papers, o.paper), formatDate(o.issued_on, lang))}
            </p>
          ))}
          {result.missing.length > 0 && (
            <div className="panel panel-note">
              <p><strong>{s.papersMissing}</strong></p>
              <ul className="rule-list">
                {result.missing.map((m) => (
                  <li key={m.kind}>{pick(m.text, lang)}</li>
                ))}
              </ul>
            </div>
          )}
          {result.same.length > 0 && (
            <p className="hint">
              <span aria-hidden="true">✓ </span>
              {s.papersSame(result.same.map((f) => pick(byId[f].short, lang)).join(", "))}
            </p>
          )}
        </div>
      )}

      {!full && (
        <>
          {papers.length > 0 && <h2>{s.papersAdd}</h2>}
          {samples.samples_only ? (
            <p className="panel panel-note">
              <strong>
                <span aria-hidden="true">⚠ </span>
                {s.photoSamplesOnly}
              </strong>
            </p>
          ) : (
            <p className="hint">{samples.reads_photos ? s.photoPrivacy : s.photoLocalOnly}</p>
          )}
          <PhotoButton camera icon="📷" label={busy ? s.reading : s.takePhoto} busy={busy} onPhoto={(file) => addPhotos([file])} />
          <PhotoButton many icon="🖼" label={busy ? s.reading : s.papersChoose} busy={busy} onPhoto={addPhotos} />
          <Fold title={s.orSample}>
            <div className="button-stack">
              {samples.documents.map((doc) => (
                <button key={doc.id} type="button" className="btn btn-outline" disabled={busy} onClick={() => add([() => checkDocument(doc.id, {})])}>
                  {s.useDocument(pick(doc.title, lang))}
                </button>
              ))}
            </div>
          </Fold>
        </>
      )}
      {papers.length > 0 && <p className="hint">{s.papersNote}</p>}
    </section>
  );
}
