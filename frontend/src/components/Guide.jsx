import { useEffect, useState } from "react";
import { t } from "../i18n.js";
import { readAloud, stopSpeaking } from "../voice.js";
import Icon from "./Icon.jsx";
import Scene from "./Scene.jsx";

const SCENES = ["tell", "match", "fill", "check"];

/** How the app works, in four short steps. Opens once for a new person, and from Help at any time. */
export default function Guide({ lang, onExample }) {
  const s = t(lang);
  const [step, setStep] = useState(0);
  const last = step === SCENES.length - 1;
  const [title, text] = s.guideSteps[step];
  useEffect(() => stopSpeaking, [step, lang]);

  return (
    <section className="guide">
      <div className="guide-top">
        <p className="progress">{s.guideStep(step + 1, SCENES.length)}</p>
        <a className="guide-skip" href="#/">{s.guideSkip}</a>
      </div>
      <Scene name={SCENES[step]} lang={lang} />
      <div aria-live="polite">
        <h1>{title}</h1>
        <p className="big-text-plain">{text}</p>
      </div>
      <button type="button" className="btn btn-quiet" onClick={() => readAloud(`guide_${step + 1}`, `${title}. ${text}`, lang)}>
        <Icon name="sound" />&nbsp;{s.hearThis}
      </button>
      {last ? (
        <div className="guide-end">
          <a className="btn btn-sun btn-wide" href="#/">{s.guideStart}</a>
          {onExample && (
            <button type="button" className="btn btn-outline btn-wide" onClick={onExample}>{s.example}</button>
          )}
        </div>
      ) : (
        <button type="button" className="btn btn-sun btn-wide" onClick={() => setStep(step + 1)}>{s.guideNext}</button>
      )}
      <div className="guide-dots">
        {SCENES.map((x, i) => (
          <button key={x} type="button" aria-label={s.guideStep(i + 1, SCENES.length)} aria-current={i === step ? "step" : undefined} onClick={() => setStep(i)} />
        ))}
      </div>
    </section>
  );
}
