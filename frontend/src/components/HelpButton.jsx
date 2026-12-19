import { useEffect, useRef } from "react";
import { t } from "../i18n.js";
import { readAloud, stopSpeaking } from "../voice.js";
import Icon from "./Icon.jsx";

/** "What do I do here?" for the page that is open, in two or three short lines. */
export default function HelpButton({ lang, page }) {
  const s = t(lang);
  const box = useRef(null);
  const lines = s.helpFor[page] || s.helpFor.home;
  const close = () => box.current?.close();
  useEffect(close, [page]);

  return (
    <>
      <button type="button" className="help-open" onClick={() => box.current.showModal()}>
        <Icon name="help" />
        <span>{s.help}</span>
      </button>
      <dialog ref={box} className="help-box" aria-labelledby="help-title" onClose={stopSpeaking} onClick={(e) => e.target === box.current && close()}>
        <div className="help-inside">
          <h2 id="help-title">{s.helpTitle}</h2>
          <ol>
            {lines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ol>
          <button type="button" className="btn btn-quiet" onClick={() => readAloud(null, lines.join(" "), lang)}>
            <Icon name="sound" />&nbsp;{s.hearThis}
          </button>
          <button type="button" className="btn btn-primary btn-wide" onClick={close}>{s.helpClose}</button>
          <a className="btn btn-quiet btn-wide" href="#/guide" onClick={close}>{s.helpGuide}</a>
        </div>
      </dialog>
    </>
  );
}
