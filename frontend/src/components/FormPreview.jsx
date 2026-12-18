import { pick, t } from "../i18n.js";
import { displayValue, formSourceText } from "../profile.js";

/**
 * The form as it fills in. Every value shows where it came from.
 * With onEdit, each row is a button that changes that answer.
 */
export default function FormPreview({ form, questions, lang, currentId, skipped, onEdit, title }) {
  const s = t(lang);
  return (
    <section className="form-preview" aria-label={title || s.formPreview}>
      {title !== false && <h2>{title || s.formPreview}</h2>}
      <ol className="preview-list">
        {form.fields.map((f) => {
          const q = questions[f.id];
          const has = "value" in f;
          const content = (
            <>
              <span className="preview-label">{pick(f.short, lang)}</span>
              {has ? (
                <>
                  <span className="preview-value">{displayValue(q, f.value, lang)}</span>
                  <span className="preview-source">{formSourceText(f, lang)}</span>
                </>
              ) : (
                <span className="preview-missing">
                  <span aria-hidden="true">○ </span>
                  {skipped?.has(f.id) ? s.skippedForNow : s.needed}
                </span>
              )}
            </>
          );
          const cls = `preview-row${f.id === currentId ? " is-current" : ""}${has ? "" : " is-missing"}`;
          return (
            <li key={f.id} className={cls} aria-current={f.id === currentId ? "step" : undefined}>
              {onEdit ? (
                <button type="button" className="preview-button" onClick={() => onEdit(f.id)}>
                  {content}
                  <span className="preview-change">{has ? s.change : s.answer}</span>
                </button>
              ) : (
                content
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
