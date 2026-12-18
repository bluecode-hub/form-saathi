import { t } from "../i18n.js";
import { canListen } from "../voice.js";

/** One large button to speak, and a small one to hear the question. Typing is always there too. */
export default function VoiceBar({ voice, lang, busy }) {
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
          {voice.listening ? s.stopListening : s.speakAnswer}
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
        <button type="button" className="btn btn-quiet" onClick={voice.readQuestion} disabled={voice.listening}>
          <span aria-hidden="true">🔊&nbsp;</span>
          {s.hearQuestion}
        </button>
        {voice.on && (
          <button type="button" className="btn btn-quiet" onClick={voice.turnOff}>
            <span aria-hidden="true">🔇&nbsp;</span>
            {s.stopReading}
          </button>
        )}
      </div>
      {canListen && <p className="hint voice-privacy">{s.voicePrivacy}</p>}
    </div>
  );
}
