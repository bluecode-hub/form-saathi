import { t } from "../i18n.js";
import Icon from "./Icon.jsx";

/** Small pictures of the app at work, for the guide and the home page. Made-up details only. */
export default function Scene({ name, lang }) {
  const s = t(lang).scene;
  const inside = {
    tell: (
      <>
        <div className="scene-bubble">“{s.said}”</div>
        <span className="scene-mic"><Icon name="mic" size={34} /></span>
        <div className="scene-chips">
          {s.found.map((x) => (
            <span key={x}><Icon name="check" size={16} /> {x}</span>
          ))}
        </div>
      </>
    ),
    match: (
      <div className="scene-sheet">
        {s.schemes.map(([title, note], i) => (
          <div key={title} className={`scene-scheme${i === 0 ? " is-best" : ""}`}>
            <span className="scene-tick">{i === 0 ? <Icon name="check" size={18} /> : "?"}</span>
            <span><strong>{title}</strong><small>{note}</small></span>
          </div>
        ))}
      </div>
    ),
    fill: (
      <div className="scene-sheet">
        {s.rows.map(([label, value]) => (
          <div key={label} className={`scene-row${value ? "" : " is-empty"}`}>
            <small>{label}</small>
            <strong>{value || "…"}</strong>
          </div>
        ))}
      </div>
    ),
    check: (
      <div className="scene-sheet scene-compare">
        <div className="scene-row"><small>{s.youSaid}</small><strong>Rs 2,50,000</strong></div>
        <div className="scene-row is-wrong"><small>{s.paperSays}</small><strong>Rs 1,80,000</strong></div>
        <p>{s.which}</p>
      </div>
    ),
  }[name];
  return <div className={`scene scene-${name}`} aria-hidden="true">{inside}</div>;
}
