/** Less-used details, closed until someone taps. */
export default function Fold({ title, children, className = "panel" }) {
  return (
    <details className={`fold ${className}`}>
      <summary>{title}</summary>
      <div className="fold-body">{children}</div>
    </details>
  );
}
