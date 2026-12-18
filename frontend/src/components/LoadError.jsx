import { t } from "../i18n.js";

export default function LoadError({ lang, message, onRetry }) {
  return (
    <div className="error-box" role="alert">
      <p>
        <span aria-hidden="true">⚠ </span>
        {message}
      </p>
      {onRetry && (
        <button type="button" className="btn btn-primary" onClick={onRetry}>
          {t(lang).tryAgain}
        </button>
      )}
    </div>
  );
}
