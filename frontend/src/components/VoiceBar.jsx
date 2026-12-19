import { t } from "../i18n.js";
import { canListen } from "../voice.js";
import Fold from "./Fold.jsx";

/** One large button to speak, and a small one to hear the question. Typing is always there too. */
export default function VoiceBar({ voice, lang, busy, speakLabel, compact = false }) {
  const s = t(lang);
  return (
    <div className="voice">
      {canListen && (
        <button
          type="button"
          className={`btn btn-outline btn-speak${voice.listening ? " is-listening" : ""}`}
          onClick={voice.listening ? voice.stopListening : voice.listen}
          disabled={busy}
        >
          <span aria-hidden="true">{voice.listening ? "■" : "🎤"}&nbsp;</span>
          {voice.listening ? s.stopListening : speakLabel || s.speakAnswer}
        </button>
      )}
      <p className="voice-status" role="status">
        {voice.listening && (voice.soFar ? `“${voice.soFar}”` : s.listeningNow)}
      </p>
      {voice.problem && (
        <p className="error-inline" role="alert">
          <span aria-hidden="true">⚠ </span>
          {s[voice.problem]}
        </p>
      )}
      <div className="voice-small">
        {!compact && <button type="button" className="btn btn-quiet" onClick={voice.readAloud} disabled={voice.listening}>
          <span aria-hidden="true">🔊&nbsp;</span>
          {s.hearQuestion}
        </button>}
        {voice.on && (
          <button type="button" className="btn btn-quiet" onClick={voice.turnOff}>
            <span aria-hidden="true">🔇&nbsp;</span>
            {s.stopReading}
          </button>
        )}
      </div>
      {canListen && !compact && (
        <Fold title={s.voicePrivacyTitle} className="fold-plain voice-privacy">
          <p className="hint">{s.voicePrivacy}</p>
        </Fold>
      )}
    </div>
  );
}

/** Shown next to the Yes button while we wait for someone to say it. */
export function YesNoStatus({ voice, lang }) {
  const s = t(lang);
  return (
    <p className={`voice-status yesno${voice.listening === "yesno" ? " is-listening" : ""}`} role="status">
      {voice.listening === "yesno" && (
        <>
          <span aria-hidden="true">🎤&nbsp;</span>
          {voice.soFar ? `“${voice.soFar}”` : s.sayYesNo}
        </>
      )}
    </p>
  );
}
